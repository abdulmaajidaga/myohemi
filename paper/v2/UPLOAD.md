# Submitting to JNER: upload steps

The decision log is not uploaded: the paper cites it as `notes/decision.md` in the public code repository
("decision log, §n"; reference `myohemirepo`, whose URL must be filled in). A PDF of it for repository readers:
`python paper/v2/tools/make_decision_log_pdf.py` (-> `paper/v2/decision_log/`, not for upload).

The working PDF (`main.tex`) carries the supplement appended, for review. The submission manuscript is a
single file in the Springer Nature template (sn-jnl, December 2024 package, `paper/v2/sn-template/`),
generated from the same sources; the supplement goes out as Additional file 1 and the figures as separate
files. Review R3, checklist §3.

## 1. Build

```bash
python -m myohemi.analysis.paper_stats && python -m myohemi.analysis.stats_tables   # Table 2, S2, S3 rows
cd paper/v2
latexmk -pdf additional_file_1.tex          # Additional file 1 first (its labels are read by main.tex)
latexmk -pdf main.tex
cd ../..
python paper/v2/tools/make_additional_file_2.py     # Additional file 2 (source data) -> paper/v2/upload/additional_file_2.zip
python paper/v2/tools/make_sn_manuscript.py         # submission manuscript -> paper/v2/upload/manuscript/
```

## 2. Submission manuscript (Springer Nature template)

`tools/make_sn_manuscript.py` writes `paper/v2/upload/manuscript/` and compiles it there:
`manuscript.tex` (one file, no `\input`, as the template asks), `manuscript.bbl`, `sn-jnl.cls`,
`sn-vancouver-num.bst`, `references_v2.bib` and the nine figure PDFs. Upload all of them; the journal
compiles the PDF itself (pdfLaTeX). The script:
- uses class options `referee` (double spacing), `lineno` (line numbers) and `sn-vancouver-num`;
- takes title, structured abstract, keywords, sections, abbreviations, Declarations and Additional files from
  the working sources, and the authors from the same people as `main.tex`'s title page (checked);
- writes the references to Additional file 1 (Tables S1–S5) out as text, so nothing prints "??";
- sets every table as `table*`: the class wraps `table` in threeparttable, which breaks a tabular inside a
  box; tables wider than the text are shrunk (adjustbox, max width).
The class itself logs one "Underfull \vbox ... while \output is active" per page (its own sample does
too); the script reports every other warning, and there are none. Never edit `manuscript.tex` by hand:
change the working sources and rerun.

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
- Repository: https://github.com/abdulmaajidaga/myohemi (Declarations, Software; reference `myohemirepo`, which the decision-log citations
  point to). Push `fix-r3` as `main` before submitting.
- Still placeholders: the release DOI (Zenodo release of the repository), the Zenodo DOI of the processed
  kinematic targets (v1 had none; its "on request"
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
