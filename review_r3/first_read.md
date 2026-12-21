# Phase 1 — cold read (PDF only, before opening code, notes or outputs)

Read: `paper/v2/main.pdf` as compiled from the starting commit `9ff6d94` (31 pages; a
fresh compile differs from the on-disk PDF only in the date line). Line numbers below
are the PDF's margin numbers.

## What the paper claims

1. **Core claim (abstract l.18–22, Results §3.3 l.427–442).** Two literature deficits
   (weakness fitted to Dewald & Beer 2001 strength ratios; a linear flexor synergy with
   gain 0.891 from the same study), added to a static posture optimiser calibrated on
   18 healthy subjects, lower the shoulder (−7.4° vs −18.8° measured) and the hand
   (−47 vs −77 mm) at the sip in 7 right-arm chronic stroke patients. Direction yes,
   size no (shoulder gap 11.4 [0.8, 21.8]°).
2. **Errors reported as results.** The model adds a 12° sideways trunk lean, axial
   trunk rotation, medial and backward hand displacement and extra elbow flexion that
   the patients do not show (l.431–439).
3. **Synergy calibration decides the size.** Matching the synergy to the patients'
   excess over controls (gain 0.430) instead of their total coupling (0.891) removes the
   lean but shrinks the predictions to −3.1° and −9 mm (l.450–465).
4. **Left-arm replication** with a plan fixed in advance (git time-stamp): measured
   −11.1°/−63 mm, predicted −9.1°/−37 mm, but −3.6° of the prediction comes from body
   size alone, and there is no left-arm control group (l.466–492).
5. **Arm-support tests without fitting**: biceps drive rises with abduction load more
   steeply than Ellis 2017's patients and the model cannot hold ≥25% load; EMG falls
   under gravity support as in Prange 2009a, but by far more (l.529–545).
6. **Bench**: gravity support lowers the stroke model's cost 39% (50%) / 65% (100%);
   31% at the excess-matched gain (l.546–563). A dynamic (CMC) version matches the
   static bench to a ratio of 0.999/0.996 in 5 of 7 stroke models (l.564–587).
7. **Novelty** (l.85–87): no openly available musculoskeletal arm combines literature
   weakness + flexor synergy + co-contraction, is judged against patient movement in a
   functional task, and accepts an external assistance law.

## What I believe on first reading

- The measurement pipeline is careful and well reported: marker names reassigned by
  position, IK residuals ≈5 mm, agreement with model-free angles, trunk angles honestly
  restricted to changes from rest, Pick honestly described as a weak test.
- The authors are unusually candid: failures are reported as results, the development
  history is disclosed in S1, the primary measure's selection bias is stated (l.305–309),
  and the left-arm replication's weaknesses are stated (l.472–487, §4.2).
- The measured differences (patients sip with the shoulder ~19° lower, the hand ~77 mm
  lower and ~36 mm more forward, no difference in trunk lean) are plausible and
  interesting in their own right.
- The no-deficit control (healthy model run on the patients' trials) is a good design:
  on the right arms it shows the deficits, not body size, drive the predicted change.

## What I doubt on first reading

1. **"Direction reproduced" is the headline, but the direction was chosen with the
   patients visible.** Table S1 (p.30): the synergy trigger was switched from the
   thorax's anterior axis to the arm's elevation axis *because* the earlier version
   raised the shoulder by +26.6° against −18.8° measured. The one thing the paper
   claims the model gets right (the sign of the shoulder change) was flipped by a
   structural choice made after seeing that sign. "No parameter was fitted to the
   patients" is literally true but a referee will read it as misleading.
2. **The two "directions" may be one.** With elbow flexion unchanged (measured −1.8°),
   a lower shoulder elevation lowers the wrist almost by geometry. Reproducing "the
   lower shoulder and hand" may be one degree of freedom counted twice. (To check with
   data: correlation of shoulder elevation and wrist height across subjects/models.)
3. **Across all 12 Drink measures the model's directions are poor.** From Table S2: the
   model's sign agrees with the measured sign in only 5 of 12 measures; it predicts
   differences whose CIs exclude zero in 11 of 12, where only 3 measured differences are
   significant; it gets the sign of one of the three significant measured differences
   (wrist forward) wrong. "Trust directions, not magnitudes" (abstract l.31, §4.4) is
   not supported by this table.
4. **The lower hand is partly a head artefact.** The stroke model bows the head 16.9°
   more (l.433, l.657–659) and the Drink target is lips-on-rim, so part of the hand's
   "correct direction" is produced by the neck, which the paper itself calls an artefact
   (§4.3 "The head bows instead of tilting back").
5. **Core gain 0.891 vs excess 0.430.** The healthy model has *zero* coupling, so the
   core stroke model's stroke−healthy coupling (0.85) is twice the measured excess
   (0.41). The paper's reason for keeping 0.891 (fixed before the analysis) is
   procedural, not scientific. At the arguably correct gain the effect is −3.1° of
   −18.8° (16%) and −9 of −77 mm (12%) — "direction reproduced" survives only in sign.
6. **The primary measured difference is not significant after correction**
   (Holm p = 0.104, l.404), and it was selected because it was the largest. Healthy
   group age/sex are not reported anywhere; patients are 36.7–67.2 y. Arm dominance of
   the right-arm patients is not reported (it is for the left-arm patients).
7. **The left-arm "replication"** compares left-arm patients (5/6 non-dominant) with
   right-arm dominant controls; the only two left-arm controls sit 11.3° lower, as far
   as the patients; the plan's time-stamp is in local git only. It replicates almost
   nothing beyond "a mirrored left arm sits lower".
8. **Numbers that do not agree inside the paper** (noticed on reading):
   - Healthy model shoulder at the sip: 73.4° (l.495, l.605) vs "72.2°, the healthy
     model's elevation" (l.498).
   - Healthy-model sip cost: 2.2 (l.494) vs 2.3 (l.514).
   - Passive elbow moment at the sip: 4.6–5.2 N m (l.502) vs 4.3–5.3 N m (l.506).
   - Healthy hand bias at the sip: −24.3 mm (l.413, Fig. 2) vs "from −16 to +12 mm"
     with the head upright (l.655).
   - Abstract "could not hold loads above 12.5%" (l.25) vs §4.3 "largest load the model
     can hold … 17%" (l.690).
   - Dynamic agreement "close under the elbow torque (median 1.08, range 1.03–3.8)"
     (l.568–569): a ratio of 3.8 is not close.
9. **Static-vs-dynamic agreement looks tautological.** With the path replanned to the
   static assisted posture and the same inner problem solved at the hold, a ratio ≈1 is
   expected by construction; it is an implementation check, not validation.
10. **Acceptance thresholds differ 1000-fold**: static solves accepted at ‖s‖ < 10⁻³ N m
    (l.219), dynamic "feasible" at slack < 1 N m (l.380).
11. **Math asserted, not shown** (Eq. 1, l.213–233): convexity is plausible for the linear
    synergy only if e(x,u) is linear in u (no clipping of adduction effort); the
    saturating alternative is certainly non-convex; "separable" holds only for the
    Lagrangian. Charging effort and force reserve on the *voluntary* command means the
    involuntary drive is free and invisible to the reserve term — a referee will ask why.
12. **Missing method details**: how the glenohumeral centre is estimated (used for
    scaling and as the origin of every wrist measure); the marker set; healthy cohort
    demographics; arm dominance; who labelled the right-arm events and how reliable.
13. **Kodek & Munih 2003** is described as "the measured subject's" (singular, l.505,
    l.640): if n = 1, the passive-triceps validation rests on one person.
14. **The EMG comparison** pairs a static instant (the sip) with EMG averaged over the
    middle 30–70% of an unsynchronised separate take; ρ = 0.43, p = 0.29 is a null result
    presented neutrally, which is fine, but the ratios (up to 214) are uninformative.
15. **Internal material in the manuscript**: ~50 "D§" pointers, file paths
    (`data/audit.COHORT_EXCLUDED`, `analysis/check_pick_elbow.py`, `output/...csv`),
    and Supplement S2/S3 headings that are empty in the text (the tables float to the
    end). Author-year citations, whereas BMC uses numbered references.

## The five questions a JNER referee would ask first

1. **How independent is the test?** The shoulder direction was reversed by a
   structural change made because it disagreed with the patients (S1, 2026-11-30); the
   Drink target and the neck were redefined with the comparison visible. Which result
   in the paper was *not* available to the developers when the model was shaped, and
   does that result (the left arm) actually test the deficits?
2. **Why is the core synergy gain the patients' total coupling (0.891) when the healthy
   model has none?** The scientifically matched gain (0.430) leaves −3.1° of −18.8°.
   Is the claim "literature deficits reproduce the direction" anything more than a sign
   that survives only at the larger, less defensible gain?
3. **What exactly is validated for a controller designer?** The bench outputs are changes
   under assistance, but no assisted-patient posture or cost is compared with data except
   EMG direction (Prange) and biceps-vs-load (Ellis, failed above 12.5%). Across the 12
   Drink measures the model's directions agree in 5. On what evidence should a designer
   "trust directions"?
4. **Is the measured patient signature solid?** 7 vs 18 subjects, controls' age/sex not
   reported, dominance not reported, primary measure chosen post hoc and Holm p = 0.104,
   left-arm effect possibly a side/mirroring offset (left-handed controls 11.3° lower).
5. **What is new relative to existing tools** (OpenSim/CMC models with weakness, MyoSuite
   MyoAssist, impairment-based exoskeleton simulation in gait, Asghari 2018, Kopke 2021)
   — and is a quasi-static two-instant bench with healthy timing useful enough to
   justify the "test bench for exoskeleton controllers" title?
