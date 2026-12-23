# Submitting to JNER: upload steps

The working PDF (`main.tex`) carries the supplement appended, for review. At upload the supplement goes out
as Additional file 1 and the figures as separate files. Review R3, checklist §3.

## 1. Build

```bash
python -m myohemi.analysis.paper_stats && python -m myohemi.analysis.stats_tables   # Table 2, S2, S3 rows
cd paper/v2
latexmk -pdf additional_file_1.tex          # Additional file 1 first (its labels are read by main.tex)
latexmk -pdf main.tex
cd ../..
python paper/v2/tools/make_additional_file_2.py     # Additional file 2 -> paper/v2/upload/additional_file_2.pdf
python paper/v2/tools/make_additional_file_3.py     # Additional file 3 -> paper/v2/upload/additional_file_3.zip
```

## 2. Main manuscript without the appended supplement

In `main.tex`:
1. delete the block from `\clearpage\appendix` to `\input{supplement_S1_history}`;
2. add `\usepackage{xr-hyper}` **before** `\usepackage{hyperref}`, and `\externaldocument{additional_file_1}`
   after it;
3. compile `additional_file_1.tex` first, then `main.tex` twice.

The references to Tables S1–S5 then still resolve; without step 2 they print "??".

## 3. Figures (separate files, numbered by first mention in the text)

| Figure | File in `figures/` |
|---|---|
| 1 | fig1_pipeline.pdf |
| 2 | fig3_healthy_fit.pdf |
| 3 | fig4_stroke_minus_healthy.pdf |
| 4 | fig2_sip_renders.pdf |
| 5 | fig5_ablation_drink.pdf |
| 6 | fig9_specification_curve.pdf |
| 7 | fig6_emg_ratio.pdf |
| 8 | fig7_arm_support_validation.pdf |
| 9 | fig8_bench_controllers.pdf |


## 4. Before upload (authors only)

- Authors, affiliations, corresponding author, ethics, competing interests, funding, contributions and
  acknowledgements are filled from v1 of the paper (`paper/title_page.txt`, `paper/declaration.txt`,
  `paper/main.tex`, `paper/cover_letter.txt`; 2026-12-23). Check them. Authors' contributions is adapted from
  the v1 cover letter's joint statement (v1 had no per-author section); JNER asks for each author's role.
- Still placeholders: the repository URL and release DOI, the Zenodo DOI (v1 had none; its "on request"
  statement would contradict the open-bench release).
- Every `[AUTHORS: ...]` note in the text (search the PDF for "AUTHORS"): healthy subjects' ages and sexes,
  archiving the left-arm analysis plan, Prange et al. 2009 full text, the licence.
- A reporting-guideline checklist (EQUATOR) must be appended at submission: STROBE (cross-sectional) fits
  the measured patient--control comparison; no EQUATOR guideline covers the simulation itself (say so in the
  cover letter).
- Cover letter: why JNER, competing interests, all authors approved, not submitted elsewhere; suggested
  reviewers optional.
- Person-first language is recommended by the journal ("a person with a stroke", not "patient"); the text
  uses "patients" throughout (about 200 times). Change it in one careful pass if the authors agree.
- Upload `main.bbl` with the sources (the journal compiles with pdfLaTeX, TeX Live 2021; `vancouver.bst` is
  part of TeX Live).
- Licence (Declarations, Software), public repository and release DOI; Zenodo DOI of the processed kinematic targets.
- Remove the internal README sections ("Problems with the rejected manuscript", the target-journal list,
  "Do not resubmit ...") before the repository goes public.
