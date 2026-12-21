# Review R3 — task list

Branch `review-r3`, started from `9ff6d94` (master, 2026-12-21).

- [x] Phase 1 — cold read of compiled PDF → first_read.md
- [x] Phase 2 — number & consistency verification → verification_report.md
  - [x] a. recompute headline numbers from output/; check numbers.md; rerun paper_stats.py and diff
  - [x] b. statistics (MWU / permutation / bootstrap / Holm family / CI method)
  - [x] c. four known inconsistencies (73.4 vs 72.2; 2.2 vs 2.3; 4.6–5.2 vs 4.3–5.3; 0.98/0.95 vs 0.99)
  - [x] d. every repeated number identical
  - [x] e. Tables S2–S3 and triceps-half sensitivity: regenerate / hand-check
  - [x] f. unit tests (+ MYOHEMI_SLOW=1)
- [x] Phase 3 — scientific scrutiny → scientific_review.md
- [x] Phase 4 — citations (local PDFs, .bib metadata)
- [x] Phase 5 — JNER readiness → submission_checklist.md
- [x] Phase 6 — writing: safe edits on branch; substantive → proposed_changes.md; structured abstract
- [x] Phase 7 — independent subagent re-verification; recompile clean; changes.diff
  - [x] a. subagent (PDF + output/ only) re-checked 17 items: 15 confirmed, 1 partly (confirms L3), 1 cannot check (A8; Holm confirmed)
  - [x] b. verdicts applied: E7 → L11 (downgraded); new E11 (applied), L12 (Methods applied, P-24), S7 (applied); E5 range corrected; P-5, P-10 updated
  - [x] c. E8, E10 outside the verifier's materials: re-checked here, kept, marked (verification_report.md §9)
  - [x] d. recompile: 0 errors, 0 warnings, 0 bad boxes, 0 undefined, 32 pages; unit tests 152 OK (3 skipped), 44.5 s
  - [x] e. changes.diff against 9ff6d94 (10 files, incl. new additional_file_1.tex): applies cleanly to a fresh extract, files identical
  - [x] f. line-number map as received → current PDF (verification_report.md §10); proposed_changes and checklist refs updated to the final build
