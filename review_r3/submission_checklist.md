# Submission checklist: JNER Research article (Phase 5)

Manuscript: `paper/v2/main.tex`, branch `review-r3`. PDF line numbers ("PDF l.") are from the
line-numbered PDF compiled on this branch (the final build of Phase 7).

Status key:
- **done**: applied on this branch;
- **authors**: needs information only the authors have;
- **open**: a decision or task still to do;
- **check**: a JNER rule I could not confirm.

**About the sources.** JNER's own guideline pages
(jneuroengrehab.biomedcentral.com/submission-guidelines/…) redirect to a Springer login and could not be
read. What was confirmed:
- the 350-word structured abstract, from a snippet of the official guidelines page;
- the reporting-guideline requirement, from the JNER home page;
- the BMC reference wording, from BMC sibling-journal pages and a third-party mirror.

Every other rule below is BMC's general format. Each one marked **check** must be confirmed on the JNER
page before upload.

---

## 1. JNER and BMC requirements

| # | Requirement | Status | Notes |
|---|---|---|---|
| 1 | Article type: Research | done | Structure fits. |
| 2 | Structured abstract (Background, Methods, Results, Conclusions), ≤ 350 words | **open** | Now 343 words, or 347 counting the 4 headings. That is under the limit but leaves no margin, and the count includes the E4 fix ("could hold at most 17%"). A 325-word version (329 with the headings) with the final numbers is in `proposed_changes.md` P-1. |
| 3 | Keywords, 3–10 | done | 7. |
| 4 | Section order: Background, Methods, Results, Discussion, Conclusions, List of abbreviations, Declarations, References | done | |
| 5 | Declarations in BMC order: Ethics approval and consent to participate; Consent for publication; Availability of data and materials; Competing interests; Funding; Authors' contributions; Acknowledgements | done (headings) / **authors** (content) | See §2 for the placeholders. |
| 6 | List of abbreviations covers every abbreviation used | done | Added SD, SLSQP and L-BFGS-B. PD is used once, so it is now written out ("proportional–derivative law"). Removed CMC, which the text never uses. |
| 7 | References: numbered in square brackets, in citation order (BMC/Vancouver) | **check**, not converted | Tested in a scratch copy; see §1.1. |
| 8 | Figures: separate files, cited in order, legends in the manuscript | done (order) / **open** (files) | Figures 1–8 are first cited in sequence. Each exists as vector PDF and as a 300-dpi PNG (1889 px = 160 mm). The file names do not match the figure numbers: rename at upload (§3.4). Size and format limits: **check**. |
| 9 | Tables: editable text in the manuscript file | done | Tables 1–2 are LaTeX tables. |
| 10 | Additional files: called "Additional file 1, 2, …", cited in sequence, and listed (name, format, title, description) in their own section | done | First cited at PDF l.98 (file 1), l.146 (file 2) and l.461 (file 3). The "Additional files" section follows the references (PDF l.993). |
| 11 | Reporting-guideline checklist attached (JNER home page: "authors are required to follow relevant reporting guidelines and append the … checklist") | **open** | No standard guideline fits a simulation study validated on secondary data. The closest for the group comparison is STROBE (observational, cross-sectional). The authors should choose one and attach it, or explain in the cover letter why none applies. |
| 12 | Line and page numbers | done | `lineno` is on. |
| 13 | Title page with all authors, affiliations and the corresponding author's e-mail | **authors** | Placeholder 1. |
| 14 | Compiles with no errors, warnings or undefined references | done | 0 errors, 0 warnings, 0 overfull or underfull boxes, 0 undefined citations or references. 32 pages. Additional file 1 builds on its own: 4 pages, clean. |

### 1.1 Reference style test (item 7)

Two lines change in `main.tex`:

```latex
\usepackage[numbers,sort&compress,square]{natbib}   % was [authoryear,round]
\bibliographystyle{unsrtnat}                        % was plainnat
```

With these lines:
- the scratch copy compiles with 0 errors and 0 undefined citations;
- every `\citet` renders as "Dewald and Beer [2]" and every `\citep` as "[2, 5–7]".

**What to avoid:**
- `vancouver.bst` is installed but not natbib-compatible. Every `\citet` then prints
  "Author undefined" (warnings for kopke2021, dewald2001 and others).
- If the BMC LaTeX template is used, take its own `bmc-mathphys.bst`, which is not installed here.

**What was needed to make the switch work:**
- One `\citealp` would have rendered "(0.63; 3)" in numbered mode. It was rewritten as
  "measured by `\citet{ellis2007}` in an earlier cohort … (0.63)" (discussion.tex:88–89; applied). It reads
  correctly in both styles.
- No other citation depends on the author–year style.

**Why the switch is not applied:** the style is not confirmed on the JNER page. Springer Nature journals
often accept any consistent style at first submission.

---

## 2. The eight author placeholders (left unchanged, as instructed)

| # | Text | Source | PDF |
|---|---|---|---|
| 1 | `[Authors and affiliations: to be completed by the authors]` | main.tex:18 | title page |
| 2 | `[Authors: confirm whether a local ethics statement is required.]` | main.tex:44 | l.780 (Ethics approval and consent to participate) |
| 3 | `[repository URL and release DOI to be added by the authors]` | main.tex:48 | l.785 (Availability) |
| 4 | `[Zenodo DOI to be added]` | main.tex:51 | l.788 (Availability) |
| 5 | Competing interests: `[To be completed by the authors.]` | main.tex:54 | l.791 |
| 6 | Funding: `[To be completed by the authors.]` | main.tex:56 | l.793 |
| 7 | Authors' contributions: `[To be completed by the authors.]` | main.tex:58 | l.795 |
| 8 | Acknowledgements: `[To be completed by the authors.]` | main.tex:60 | l.797 |

On placeholder 2: the BMC ethics declaration for secondary use of public anonymised data usually names
the original approving committee. U-Limb's own statement should be quoted or cited rather than
paraphrased. Whether a local waiver is needed is the authors' decision.

---

## 3. What to package, file by file

### 3.1 Main manuscript

- **Files:**
  - `main.tex`, `abstract.tex`, `intro.tex`, `methods.tex`, `results.tex`, `discussion.tex`,
    `conclusion.tex`;
  - `references_v2.bib`, or the generated `main.bbl`, which BMC prefers;
  - figure legends in the text, figure files uploaded separately (§3.4).
- **At upload, remove the appended supplement and keep its cross-references working:**
  1. In `main.tex`, delete the block from `\clearpage\appendix` to `\input{supplement_S1_history}`.
  2. Add `\usepackage{xr-hyper}` *before* `\usepackage{hyperref}`, and
     `\externaldocument{additional_file_1}` after it.
  3. Compile `additional_file_1.tex` first.
- **Result:** the 8 references to Tables S1–S3 still render. Without step 2 they print "??".
- **Why it is not done now:** the single PDF, with the supplement appended, is easier to review.

### 3.2 Additional file 1: supplementary tables S1–S3 (PDF)

- Build `paper/v2/additional_file_1.tex`: pdflatex twice. This wrapper is new on the branch. It
  `\input`s the same `supplement_S1_history.tex`, so the two cannot drift.
- Contents:
  - S1: development history;
  - S2: every measure;
  - S3: robustness of the statistics.
- Done for packaging:
  - Table S2's caption no longer `\ref`s the main text. It now reads "as Table 2 of the main text".
  - The decision-log pointers in Table S1 are short ("§14"), defined in S1's opening paragraph as sections
    of Additional file 2.

### 3.3 Additional file 2: decision log (PDF made from `notes/decision.md`)

- Convert with pandoc, keeping the section numbers exactly. The paper cites §3, 6, 7–8, 8, 9, 10, 11, 11c,
  11d, 11d–12, 12, 13, 14, 14–15, 15, 16 and 17.
- §10 sits *after* §17 in the file. Do not renumber; keep the original numbering or add a note on it.
- **Before release, the authors should correct these places, where the log disagrees with the paper or
  with the sources.** They are flagged here only; the notes were not edited, as instructed.

| decision.md | Says | Correct value / paper | Evidence |
|---|---|---|---|
| row near line 275 (§14) | Dewald secondary-flexion interval 0.67–1.04 | 0.77–0.94 (paper, methods PDF l.276) | Dewald & Beer 2001 Fig. 4 (p. 278), bars are 95% CIs; verification_report §8.2 |
| Yoshida entry | passive internal-rotation torque 3.8–4.3 N m | paper says 3.7–4.3 (discussion.tex:≈102) | Japanese full text not checked; one of the two is a transcription slip |
| §15 Pick elbow | "with the trunk held at the measured angles the elbow matches" | 1 of 2 patient trials matches, the one healthy trial is infeasible (verification E5) | `output/diagnostics/pick_fixed_trunk_solves.csv` |
| §15 labelling sensitivity | max 1.7° (left arms) | 1.5° on the reconstruction | `review_r3/scripts/label_sensitivity.py` |

- Also read the log for anything that should not be published, such as internal remarks or the names of
  people other than the authors. Patients appear only as S-codes.

### 3.4 Figures (upload as separate files, numbered by their place in the paper)

| Figure | File in `paper/v2/figures/` | Upload as |
|---|---|---|
| 1 | fig1_pipeline.pdf | Figure 1 |
| 2 | fig3_healthy_fit.pdf | Figure 2 |
| 3 | fig4_stroke_minus_healthy.pdf | Figure 3 |
| 4 | fig2_sip_renders.pdf (1.5 MB, raster renders inside a PDF) | Figure 4 |
| 5 | fig5_ablation_drink.pdf | Figure 5 |
| 6 | fig6_emg_ratio.pdf | Figure 6 |
| 7 | fig7_arm_support_validation.pdf | Figure 7 |
| 8 | fig8_bench_controllers.pdf | Figure 8 |

### 3.5 Additional file 3: source data (ZIP of CSV)

- **What:** the 187 tracked files under `output/` (15 MB), with a one-page index. The index should map
  each table, figure and text-only number to its file; `paper/v2/numbers.md` already maps Figs 2 and 4–8
  and Tables 1–2.
- **Files the text cites directly:**
  - `paper/paper_stats.csv`;
  - `paper/paper_stats_full_model_triceps_half.csv`;
  - `paper/synergy_gain_uncertainty.csv`;
  - `paper/synergy_excess_matched*.csv`;
  - `posture/left_replication_stats.csv`;
  - `posture/left_replication_pooled_stats.csv`;
  - `bench/gravity50_gain_check/`;
  - `envs/b3_consistency.csv`.
- **Superseded folders:**
  - These are `posture/superseded/`, `posture/calib/rim_first_try/` and `posture/calib/rim_neck_m31/`.
  - They document the history in Table S1. Keep them, but label them as superseded in the index.
- **Column definitions:** the index must define every column a reader could misread. Two found in
  Phase 7:
  - `B_success` in `envs/b3_consistency.csv` and `success` in the dynamic scorecards:
    - These are the environment's task-success flag: lips–rim distance under 10 mm and tilt error
      under 10° (`envs/drink_env.py:225`). They are not the 1 N m feasibility criterion of the Methods.
    - S1 and S3 carry `B_success = True` with 60–212 N m of reserve slack.
    - The scorecards' Warnings section flags any slack above 1e-3 N m, but a reader of the bare CSV will
      not see it.
  - The model columns of `emg_audit/emg_pattern_model_vs_emg.csv`: these average the Pick and Drink
    solves (verification L12).
- **Not included:** per-frame IK files, which are untracked. The processed kinematic targets go to Zenodo
  (placeholder 4).

---

## 4. Changes made on the branch for submission (Phase 5)

| Change | Count | Where |
|---|---|---|
| "D§n" pointers to the decision log in the main text → "Additional file~2, §n" (multiple sections as "§§6 and 11c", "§§7--8") | 38 | methods 30, results 5, discussion 3 |
| "D§n" in Table S1 → "§n", defined in S1's opening paragraph | 13 | supplement |
| Definition rewritten: "…decision log, provided as Additional file~2; 'Additional file~2, §n' refers to its section n" | 1 | methods.tex:4–5 |
| Repository paths removed from the text: `analysis/*.py`, `output/*.csv`, `data/audit.COHORT_EXCLUDED`, `Patients_details_MHH_extended.docx`, `python -m myohemi.bench run-dynamic` | 17 → 1 | Output tables → "(Additional file~3)". Scripts dropped: the decision-log section named beside them describes them. Patient file → "the dataset's patient information file". The dynamic-bench command → "a Python file passed to the bench's command-line interface; the command and the checks are in Additional file~2, §16". The one path kept is `notes/decision.md` in the Availability statement, where a repository location belongs. Software names (`myoarm_r`, `myo-sim`) are kept. |
| "Supplement S1", "Supplementary Table~S2" (typed) and "Supplementary Table~\ref{…}" → "Additional file~1, Table~\ref{…}" | 10 | intro, methods, results, discussion |
| "Additional files" section after the references; the Availability statement now names Additional file 3 | 2 | main.tex |
| One `\citealp` rewritten so that it also works in numbered style | 1 | discussion.tex:88–89 |
| LaTeX: `array` package; Table S1 columns ragged-right at `\footnotesize`; supplement floats `[!ht]` with `\clearpage` per section | — | removed 2 overfull boxes, 1 underfull box and 3 float warnings |
| Standalone `additional_file_1.tex` | new file | paper/v2 |

One "D§" remains, in a LaTeX comment (results.tex:2). It is not rendered.

---

## 5. Software and data availability: what a reviewer who clones the repository will hit

| # | Problem | Evidence | Fix |
|---|---|---|---|
| 1 | No public repository and no archived release | `git remote -v` is empty; placeholders 3–4 | Push a public repository, tag the submission version, archive it on Zenodo (GitHub integration), and cite the DOI. |
| 2 | No licence | No LICENSE file in the repository | Choose one: Apache-2.0 matches MyoSuite and myo-sim. Add it, and name it in the Availability statement. |
| 3 | Dependencies unpinned, no lock file | pyproject.toml pins only `myo-sim==0.2.5`. It has `myosuite>=3.1` and `mujoco<4`; numpy, scipy and pandas are open. The posture solver's SLSQP and L-BFGS-B results can move between SciPy versions. | Commit a lock file from the environment that produced the paper. The versions on this machine were: Python 3.11.18, mujoco 3.17.0, myosuite 3.1.0, myo-sim 0.2.5, numpy 2.4.6, scipy 1.17.1, pandas 3.1.1, matplotlib 3.11.2, pyyaml 6.0.3, threadpoolctl 3.8.0, gymnasium 1.2.3. |
| 4 | Undeclared direct dependency | `src/myohemi/envs/drink_env.py:35` imports gymnasium. It installs today only because myosuite requires `gymnasium<1.3`. | Add `gymnasium<1.3` to `dependencies`. |
| 5 | Raw data not in git and no instructions to obtain it | `data/kinematic/` is gitignored. The README says only that a copy is "tracked in the archived fork repo", which is not public. | Add a "Data" section with where to download the U-Limb MHH files, the folder layout expected under `data/kinematic/{healthy,stroke}/`, and which files are set aside (left arms, S5/S14). Without the data, the tests that need it skip; the rest pass. |
| 6 | Full reproduction time not stated | `run_full` and `left_replication` take about 1.5 h each | One line in the README: how long, and which command regenerates which table. |
| 7 | Test timings in CLAUDE.md are stale | Measured 42 s (152 tests, 3 skipped) and 173 s with `MYOHEMI_SLOW=1`. CLAUDE.md says about 20 s and +30 s. | Update CLAUDE.md (flagged, not edited). |

---

## 6. README and notes that contradict the paper

### 6.1 README.md: contradictions found, and the fixes applied on the branch

| README | Says | Paper / repository | Applied fix |
|---|---|---|---|
| l.65 | IK "agrees with stage 3 at r = 0.99–1.00 (trunk, elbow) and 0.99 (shoulder elevation)" | r 0.98–1.00 elbow and trunk; 0.98 healthy / 0.95 stroke shoulder elevation (results PDF l.398; Table 1; `output/ik4/validation.csv`) | Replaced with the paper's values. |
| l.79 | "`envs/` — **Empty.**" | `src/myohemi/envs/` holds the dynamic environment (6 files); README l.285 says so too | Row now describes the dynamic environment. |
| l.157 | "**EMG** (to obtain)" | The paper analyses the MHH EMG (14 healthy subjects, 7 patients) | "(used, for activation patterns only; not synchronised with the kinematics)". |
| l.289 | "`paper/` — rejected trunk-IK manuscript" | `paper/v2/` is the current manuscript | Layout line now names both. |
| l.273–286 | Layout omits `controller/` and most of `analysis/` | Both are in `src/myohemi/` | `controller/` added; `analysis/` line widened. |

### 6.2 README.md: drafts the authors should decide on (not applied)

1. **Scope (l.111–116).** The README says "The project stops there. An exoskeleton/controller benchmark
   built on that arm is future work". This contradicts the paper's title and its §2.8, §3.6 and §3.7.
   Draft replacement:
   > **Scope.** A MyoSuite arm whose stroke deficits come from the literature, judged against the MHH
   > patients' drinking kinematics, and released as a quasi-static and a dynamic test bench for
   > upper-limb exoskeleton assistance laws. What the model reproduces and what it does not is in
   > `docs/MODEL_CARD.md` and in the paper's Results; bench results should be read as directions, not
   > magnitudes.
2. **Audit claim (l.176–178).** The README says "Its numbers, citations, consistency and novelty claims
   were audited on 2026-12-18 … a rerun from the raw files reproduced the numbers". This review found 10
   verified errors (`review_r3/verification_report.md`). Draft:
   > An independent verification (review_r3/, 2026-12-21) reproduced the statistics exactly and
   > corrected ten local errors; see `review_r3/verification_report.md`.
3. **Internal sections.** Before the repository goes public, remove or move to `notes/`:
   - "Problems with the rejected manuscript" (l.83–106);
   - the target-journal list (l.172–175);
   - "Do not resubmit the rejected manuscript".

   A public README that discusses a rejected manuscript invites questions the paper does not need.
4. **Co-contraction (l.70).** The README gives "elbow CCI 0.40 healthy vs 0.74 stroke, p = 0.010". That is
   the Falconer–Winter co-contraction index, the second measure computed by
   `analysis/cocontraction_emg.py`. The paper uses the other measure: the gain, i.e. the slope of triceps
   on biceps, 0.25 in healthy subjects and 0.70 in the patients' EMG. Name the paper's measure in the
   README.
5. **Data note (l.296–301).** Replace it with the download instructions in §5 item 5. The "archived fork
   repo" is not available to readers.

### 6.3 notes/status.md and notes/decision.md (flagged only, not edited)

| File:line | Says | Contradicted by |
|---|---|---|
| status.md:98 | "Healthy Drink hand 24 mm low (unexplained)" | status.md:22 and the paper's Discussion (head flexion at the sip). The "Open" list is stale. |
| status.md:85–87 | Passive triceps: "no human reference read … (pending)" | status.md:12, and the paper's Kodek comparison and full-cohort sensitivity (both done) |
| status.md:88–89 | "With the trunk at its measured angle the elbow matches" | verification E5 (1 of 2 patient trials; the healthy test is infeasible) |
| status.md:42 | "posture within 0.011°" | Not a contradiction. The paper's 0.003° covers the five stroke models it reports; 0.011° includes S1 and S3 under the elbow torque (`b3_consistency.csv`, `replan_vs_A_assisted_max_deg`). |
| decision.md | The four rows in §3.3 | See §3.3 |
| CLAUDE.md | "r = 1.00 trunk and elbow, 0.99 shoulder elevation"; test timings | Paper values (§6.1); measured timings (§5 item 7) |

---

## 7. Content proposals from the brief that belong in Phase 6

These are substantive, so they are in `proposed_changes.md` and not applied:
- the structured abstract (P-1);
- stronger Conclusions, about 160 words (P-2);
- a stronger dynamic-environment paragraph (P-3);
- a summary table of the synergy-gain, left-arm and dynamic results (P-4).
