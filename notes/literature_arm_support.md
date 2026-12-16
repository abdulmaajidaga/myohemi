# Arm (gravity / abduction) support and the paretic arm: measured effects

Compiled 2026-12-16 for validating the quasi-static exoskeleton bench: the model
gets gravity support at the shoulder (a fraction of arm weight), and its predicted
change is compared with what patients show.

Rules followed: only numbers printed in the papers are quoted. "Full text" means
the whole paper was read. "Abstract only" means nothing beyond the abstract was
available. Nothing below is estimated from figures. FMA-UE is out of 66 unless the
paper says otherwise. None of these cohorts can be ranked against the MHH cohort,
whose 16–20 is out of 20 (see CLAUDE.md).

Note on access: the three Dewald-lab core papers (Sukal 2007, Ellis 2008, Beer
2007) are free NIH author manuscripts on PMC. From here the PMC pages return a
reCAPTCHA, Europe PMC's full-text service returned HTTP 500, and the NCBI BioC
open-access service does not hold them. Open them in a browser (links below).

---

## 1. Sukal, Ellis & Dewald 2007: work area against abduction load

Sukal TM, Ellis MD, Dewald JPA. Shoulder abduction-induced reductions in reaching
work area following hemiparetic stroke: neuroscientific implications. *Exp Brain
Res* 2007;183(2):215–223. doi:10.1007/s00221-007-1029-6. PMC2827935 (free author
manuscript).

**Access: abstract only.** The numbers (loads as % of maximum abduction torque,
work area per load) are in the full text, which could not be fetched.

- Cohort: "18 individuals with stroke" (abstract). FMA and chronicity are not in
  the abstract.
- Protocol (abstract): ACT3D robot. Subjects "attempt to reach while
  simultaneously generating various levels of active shoulder abduction torque".
- Result (abstract, verbatim): "an incremental increase of abnormal coupling of
  elbow flexion for greater levels of shoulder abduction in the paretic limb that
  results in a reduction in available work area as a function of active limb
  support."
- The Ellis 2016 review (§5) describes the general protocol behind these papers
  (full text read). Loads are "percentages of the participant's maximum isometric
  shoulder abduction strength including but not limited to 0, 12.5, 25, 37.5, 50,
  62.5, 75, 87.5, and 100 %". It also says "Prior work has also provided loading
  as a percentage of limb weight". The review does not say which scheme Sukal 2007
  used.
- **To fetch:** https://pmc.ncbi.nlm.nih.gov/articles/PMC2827935/ (Results,
  tables, figure captions).

## 2. Ellis, Sukal, DeMott & Dewald 2008: work area against limb loading, and clinical scores

Ellis MD, Sukal T, DeMott T, Dewald JPA. Augmenting clinical evaluation of
hemiparetic arm movement with a laboratory-based quantitative measurement of
kinematics as a function of limb loading. *Neurorehabil Neural Repair*
2008;22(4):321–329. doi:10.1177/1545968307313509. PMC2826208 (free author
manuscript; PDF nihms-175833).

**Access: abstract only.**

- Cohort: "11 individuals with chronic hemiparetic stroke", tested "on 2 separate
  occasions". FMA values are not in the abstract.
- Protocol: work area along clockwise and counterclockwise hand paths "under 9
  limb-loading conditions ranging from no load to twice the weight of the upper
  extremity". Clinical battery: FMA, Chedoke-McMaster, Reaching Performance Scale,
  Modified Ashworth, Stroke Impact Scale.
- Result (verbatim): "A reproducible test-retest reduction in work area was found
  when participants were required to support up to and beyond the weight of their
  limb. Work area was correlated with most upper extremity clinical assessments."
- Elbow-extension and reaching-distance numbers per load were not available.
- **To fetch:** https://pmc.ncbi.nlm.nih.gov/articles/PMC2826208/

## 3. Ellis, Sukal-Moulton & Dewald 2009: progressive abduction loading (RCT)

Ellis MD, Sukal-Moulton T, Dewald JPA. Progressive shoulder abduction loading is a
crucial element of arm rehabilitation in chronic stroke. *Neurorehabil Neural
Repair* 2009;23(8):862–869. doi:10.1177/1545968309332927. PMC2833097.

**Access: full text** (PMC author manuscript, via the NCBI BioC service).

- Cohort: 14 chronic, "moderate to severe hemiparesis", aged 50–78. FMA 10–43/66;
  inclusion 10–50/66. Per-subject FMA (Table 1): experimental group 10, 14, 37,
  18, 34, 14, 12; control group 25, 17, 43, 24, 35, 15, 10. Time since stroke is
  not given beyond "chronic".
- Work-area protocol: ACT3D, trunk strapped ("also minimizing shoulder girdle
  movement"), shoulder at 90° abduction. Hand drawn in a slow circle at about
  5°/s, first on the haptic table, then lifted. "Shoulder abduction loading was
  expressed as a percentage of arm weight ... from 0% to 200% of arm weight in
  increments of 25%." 0% means the arm is lifted off the table but the robot
  carries its full weight; 100% is "equivalent to reaching under normal
  gravitational loading conditions" (Fig. 2 caption). Work area is normalised to
  the area achieved on the table.
- Intervention: 8 weeks, 3 sessions per week. The experimental group reached
  while actively supporting a progressive fraction of arm weight. The control
  group did the same reaches on the table.
- Results relevant here:
  - Baseline work area falls with load. This is shown in a figure only; **no
    per-load baseline numbers are printed.**
  - Post-hoc gain in work area, experimental vs control: "50% (P = .05), 100%
    (P = .04), 125% (P = .05), and 175% (P = .01) ... work area improvements in
    the experimental group of 26%, 38%, 54%, and 68%".
  - Isometric strength did not change. Elbow MVT EMG in the experimental group,
    pre/post: triceps lateral 77 ± 3% / 75 ± 5%, triceps long 63 ± 4% / 64 ± 4%;
    antagonist brachioradialis 13 ± 3% / 14 ± 4%, biceps 16 ± 4% / 16 ± 3%.
  - From the Discussion: "Work area is reduced at the 0% abduction loading level
    due to a relative activation of abductors to counter abnormal coactivation of
    adductors during elbow extension." In other words, lifting the arm off the
    support costs work area even when the robot carries all of its weight.
- Companion single-group study: Ellis MD, Sukal-Moulton TM, Dewald JPA, *IEEE
  Trans Robot* 2009;25(3):549–555, doi:10.1109/TRO.2009.2017111, PMC2908491 (full
  text read). n = 8, FMA 10–37. Same nine loads (0–200% arm weight). After
  training, work area rose at 100/125/150/175% loads by "42%, 60%, 59%, and 71%".
  FMA went from 19 ± 4 to 22 ± 4 (p = 0.07). No baseline numbers per load.

## 4. Studies with and without arm support (kinematics, EMG)

### 4a. Prange et al. 2009: gravity compensation during reach and retrieval (stroke)

Prange GB, Jannink MJA, Stienen AHA, van der Kooij H, IJzerman MJ, Hermens HJ.
Influence of gravity compensation on muscle activation patterns during different
temporal phases of arm movements of stroke patients. *Neurorehabil Neural Repair*
2009;23(5):478–485. doi:10.1177/1545968308328720.

**Access: full text** (University of Twente repository PDF).

- Cohort (Table 1): n = 8 analysed (10 recruited). Time post-stroke median 3.5
  months (range 1–42). FM median 43.5 (33–60)/66. Described as "mild hemiparesis"
  in the abstract and "mildly to moderately affected" in the Discussion.
- Device: Freebal, a passive spring device with cables to wrist and elbow braces.
  "The amount of gravity compensation is easily adjustable to the arm weight of
  the participant". **The fraction used is not printed.** Trunk strapped, wrist
  splinted.
- Task: repeated reach and retrieval on a table between 2 targets 35 cm apart, for
  30 s at self-selected speed. Start: upper arm parallel to trunk, elbow about 90°.
- Kinematics (Table 2, without vs with compensation, mean ± SD): elbow excursion
  44.8 ± 7.1° vs 46.5 ± 10.1°; shoulder plane excursion 52.5 ± 12.3° vs
  50.0 ± 21.2° (n = 6); shoulder elevation excursion 17.1 ± 5.0° vs 18.1 ± 8.9°.
  None of these differ. Movement time 2.13 ± 0.67 s vs 2.55 ± 0.85 s (P < .05).
- Postures (text): "Shoulder elevation was somewhat larger at the start of reach
  with gravity compensation than without (59 ± 4º and 53 ± 5º, respectively;
  P = .021). This resulted in a slightly larger extension of the elbow to reach the
  target with gravity compensation (137 ± 7º and 132 ± 8º, respectively;
  P = .001)." Elbow is 180° at full extension.
- EMG (biceps long head, triceps long head, anterior, middle and posterior
  deltoid, upper trapezius; smoothed rectified EMG, not normalised to MVC):
  "decreased from 25% to 50% during movements with gravity compensation in 5 out
  of 6 muscles". During reach, every muscle except triceps was lower (P ≤ .001).
  During retrieval the decrease "occurred in all muscles". The timing pattern
  across movement phases did not change. Per-muscle ratios are in Fig. 5 only.

### 4b. Prange et al. 2010: full weight compensation vs resisted shoulder elevation (Dampace)

Prange GB, Jannink MJA, Stienen AHA, van der Kooij H, IJzerman MJ, Hermens HJ. An
explorative, cross-sectional study into abnormal muscular coupling during reach in
chronic stroke patients. *J Neuroeng Rehabil* 2010;7:14.
doi:10.1186/1743-0003-7-14. PMC2850340.

**Access: full text.**

- Cohort: 13 chronic stroke (7–126 months; 26 ± 31), FM 51 ± 13/66 (range 22–65;
  9 mild, 4 moderate), and 5 healthy.
- Conditions: "compensation of 100% of a person's arm weight" vs a brake
  resisting shoulder elevation at 80% of the torque needed to lift the arm. In
  stroke patients that resistance was 23–65% of maximal shoulder elevation torque.
  This is support vs added load, not support vs none. Trunk strapped.
- Task: upward and outward reach to a target just below shoulder height, 30°
  lateral, 20 repetitions.
- Kinematics: "Maximal elbow (E) and shoulder elevation (SE) angles (at the end of
  reach) and their excursions (ROM) were 7° to 14° smaller with resistance"
  (p ≤ 0.004). This held in both groups and did not differ between stroke and
  healthy subjects. Per-group means are in Fig. 2 only.
- EMG: all muscles rose with resistance (p ≤ 0.007). The authors found no
  abnormal coupling at this level in these mild-to-moderate patients.

### 4c. Prange et al. 2009: gravity compensation in healthy elderly (the "Krabben 2012" in the request)

Prange GB, Kallenberg LAC, Jannink MJA, Stienen AHA, van der Kooij H, IJzerman MJ,
Hermens HJ. Influence of gravity compensation on muscle activity during reach and
retrieval in healthy elderly. *J Electromyogr Kinesiol* 2009;19(2):e40–e49.
doi:10.1016/j.jelekin.2007.08.001. (This title is by Prange et al., not Krabben.)

**Access: abstract only (paywalled).** n = 10 healthy elderly. "The level of muscle
activity was lower with gravity compensation in all muscles, reaching significance
in biceps, anterior deltoid and trapezius (p ≤ 0.026). The muscle activation
pattern did not differ (p ≥ 0.662)."

Krabben T et al., *J Neuroeng Rehabil* 2012;9:44 (PMC3443435, full text read) is a
training study: 7 chronic stroke, 18 sessions of gravity-compensated training,
FM median 25.5. It reports pre/post changes, not the immediate effect of
support, so it is not useful here.

### 4d. Esser et al. 2025: Myoshirt exosuit at 30–40% gravity support, including a drinking task

Esser A, Müller F, Manczurowsky J, Hasson CJ, Unger T, et al. Impact of a shoulder
exosuit on range of motion, endurance, and task execution in users with
neurological impairments. *Wearable Technologies* 2025.
doi:10.1017/wtc.2025.10024. PMC12441642.

**Access: full text.**

- Cohort: 9 participants, mixed pathology; 8 analysed. Stroke participants
  (Table 1): 002 (mild, 3 months post), 003 (severe, 4 months), 005 (severe, 16
  months). The others had MS, brachial plexus injury, Laing myopathy, polio, or an
  unstated pathology. Stroke inclusion required FMA-UE 10–50, but per-subject FMA
  is not reported; impairment is self-rated.
- Support: active cable exosuit. Software support level as % of the estimated arm
  gravity torque, chosen by the participant: **30% or 40%** (capped at 40%). The
  order was fixed, without the device first.
- Results:
  - Drinking task (Alt Murphy protocol, n = 5, cereneo participants only):
    "elbow extension increased by 13.5% (t = 7.52, p = .002) during the reaching
    phase". This is a percentage change; absolute angles are not printed.
  - Isolated ROM, not significant: shoulder abduction max 72.5° → 71.1°; shoulder
    flexion max 80.0° → 76.6°; total elbow ROM 97.9° → 86.0°.
  - Hand reachable area 1,271 → 1,088 cm² (−4.97%, not significant).
  - Endurance holding the arm at 90° flexion: 49.5 → 65.4 s (+78.7%, p = .047).
- Trunk, shoulder elevation at the mouth, and EMG are not reported for the
  drinking task.

### 4e. Arnold et al. 2025: soft pneumatic shoulder robot, including simulated drinking

Arnold J, Pathak P, Jin Y, Pont-Esteban D, McCann CM, et al. Personalized ML-based
wearable robot control improves impaired arm function. *Nat Commun* 2025.
doi:10.1038/s41467-025-62538-8. PMC12317069.

**Access: full text** (nature.com HTML; supplementary tables not read).

- Cohort (Table 1): 5 stroke patients, FMA-UE 35, 31, 55, 31, 53 **out of 60**
  (motor score without reflexes), and 4 with ALS.
- Support: an inflatable actuator under the arm, with ML intention detection.
  Gravity compensation comes from a per-user hysteresis model; no fixed % of arm
  weight is given. Compared robot ON vs OFF.
- Results (all 9 participants, individuation tasks): shoulder elevation/depression
  ROM +17.5 ± 4.6° (p = 0.004), elbow +10.6 ± 2.4° (p = 0.002), wrist +7.6 ± 2.8°.
- Trunk centre-of-mass displacement, functional tasks (brushing teeth, combing
  hair, drinking, eating pooled; n = 8): UP −11.9 ± 3.9%, DOWN −12.9 ± 4.6%.
  Stroke subgroup, all tasks combined: −12.6 ± 3.0% (p = 1.05×10⁻⁴).
- Drinking is not reported separately, and there is no EMG at the end posture.

### 4f. Iwamuro et al. 2008: Therapy Assistant WREX (passive gravity-balancing orthosis)

Iwamuro BT, Cruz EG, Connelly LL, Fischer HC, Kamper DG. Effect of a
gravity-compensating orthosis on reaching after stroke: evaluation of the Therapy
Assistant WREX. *Arch Phys Med Rehabil* 2008;89(11):2121–2128.
doi:10.1016/j.apmr.2008.04.022.

**Access: abstract only (paywalled).** n = 10 chronic. With WREX, reaching distance
improved for all subjects and targets (P < .001). Biceps activity fell across all
targets during the reach (P < .05). Anterior deltoid fell marginally (P < .055).
Triceps (P = .47) and brachioradialis (P = .28) did not change. Magnitudes are not
in the abstract. **The full text is worth getting:** it has EMG for biceps,
triceps and anterior deltoid with and without passive support.

### 4g. Kopke, Ellis & Hargrove 2025: ACT3D support conditions in a lift-and-reach task

Kopke JV, Ellis MD, Hargrove LJ. Human-in-the-loop myoelectric pattern recognition
control of an arm-support robot to improve reaching in stroke survivors. *IEEE
Trans Neural Syst Rehabil Eng* 2025. doi:10.1109/TNSRE.2025.3549376. PMC12013382.

**Access: full text.**

- Cohort: n = 5, more than 6 months post-stroke. Inclusion FMA 10–40/66;
  per-subject FMA not printed. Trunk strapped. Shoulder held at 80–100°
  abduction, reaching forward in the horizontal plane.
- Conditions: no support, tabletop, **full limb-weight support**, and two
  real-time EMG-controlled supports.
- Table I, "Elbow Joint Excursion" per participant 1–5, mean (SD), degrees.
  Values appear to be the elbow angle at maximal reach (smaller = more extended),
  given that the authors report support "increased elbow extension"; the paper
  does not state this convention in the text read here.

  | Condition | P1 | P2 | P3 | P4 | P5 |
  |---|---|---|---|---|---|
  | Table | 20 | 32 | 35 | 37 | 50 |
  | Full limb weight | 20 | 37 | 35 | 40 | 45 |
  | No support | 35 | 49 | 49 | 72 | 91 |

- Group means: position control 41.5 (10.4) vs no support 59.1 (21.9), p = 0.030.
  Force control 37.7 (10.4), p = 0.037.
- Shoulder horizontal adduction (Table II), no support → full limb weight: P1 86 →
  89, P2 63 → 70, P3 50 → 54, P4 49 → 70, P5 61 → 67°.
- Summed normalised shoulder EMG (three deltoid heads plus a fourth shoulder
  muscle, named upper trapezius in one place and supraspinatus in another): no
  support 13633.6 (2458) vs position control 7188.8 (1315.6) (p = 0.001) and force
  control 8287.9 (1905.3). No EMG numbers are given for the static full-support
  condition.

### 4h. Williams 2018: upper-arm support by robot, virtual reaching

Williams MR. A pilot study into reaching performance after severe to moderate
stroke using upper arm support. *PLoS One* 2018;13(7):e0200787.
doi:10.1371/journal.pone.0200787. PMC6049950.

**Access: full text.**

- Cohort: n = 9, 2–12 years post-stroke, FMA-UE 18–46 (Table 1).
- Support: a HapticMaster at the upper arm. The limb weight was measured, then
  "scaled up by 50% ... to achieve a 'neutral' gravity assistance".
- Table 2 gives the proportion of participants whose mean EMG was lower with
  support. Anterior deltoid 78–100% and trapezius 89–100% across targets.
  **Biceps 44% for the target needing the least elbow extension, rising to 100%
  for the target needing the most** (r = 0.99 at 10 cm, 0.90 at 20 cm). Triceps
  56–78%. Only proportions are printed, not EMG magnitudes.

### 4i. Ellis, Schut & Dewald 2017: flexion synergy vs abduction load during reaching

Ellis MD, Schut I, Dewald JPA. Flexion synergy overshadows flexor spasticity
during reaching in chronic moderate to severe hemiparetic stroke. *Clin
Neurophysiol* 2017;128(7):1308–1314. doi:10.1016/j.clinph.2017.04.028.
PMC5507628.

**Access: full text.**

- Cohort: n = 26 chronic, FMA 27.19 ± 6.00/66, MAS elbow flexors 2.19 ± 0.63.
- Protocol: ACT3D ballistic reach from 90° shoulder abduction, 110° elbow flexion,
  40° horizontal adduction, to a target 10° short of full elbow extension. Loads
  of 0, 12.5, 25, 37.5 and 50% of maximum abduction torque; 0% means the arm is
  lifted but its weight is carried by the robot.
- Biceps EMG at lift (normalised; median (IQR)) rises monotonically with load:
  0% 0.07 (0.03–0.12); 12.5% 0.09 (0.04–0.17); 25% 0.15 (0.07–0.30); 37.5% 0.16
  (0.06–0.35); 50% 0.19 (0.12–0.40). This is a direct measure of how much
  support suppresses synergy-driven elbow flexor drive at a static posture.
- Brachioradialis at lift: 0.08, 0.06, 0.10, 0.10, 0.10 at the same loads.
- Peak elbow extension velocity (normalised to the table condition): 0.77 at 0%,
  0.63 at 37.5%, 0.54 at 50% ("30% slower").

### 4j. Beer et al. 2004 and 2007: air-bearing support vs active support

- Beer RF, Dewald JPA, Dawson ML, Rymer WZ. *Exp Brain Res* 2004;156:458–470,
  doi:10.1007/s00221-003-1807-8. **Abstract only (paywalled).** n = 8 chronic.
  Free (unsupported) movements showed "a target-dependent restriction in the
  hand's work area that reflected a reduced range of active elbow extension".
- Beer RF, Ellis MD, Holubar BG, Dewald JPA. *Muscle Nerve* 2007;36:242–250,
  doi:10.1002/mus.20817, PMC2866301 (free author manuscript, blocked from here).
  **Abstract only.** n = 10. "The speed and range of elbow extension movements
  were negatively impacted by actively supporting the paretic limb against
  gravity", and this was not related to proximal weakness.

### 4k. Searched for and not usable

- **Drinking or reach-to-mouth task in stroke with vs without passive support
  (Armeo, SaeboMAS) reporting elbow, shoulder elevation and trunk at the mouth:**
  no such study was found. The closest are Esser 2025 (elbow extension in the reach
  phase only, 30–40% support) and Arnold 2025 (drinking pooled with other ADLs).
- **Kloosterman et al. 2010** (*J Rehabil Res Dev* 47:617, doi:10.1682/jrrd.2010.02.0014)
  is in **cervical SCI, not stroke**. Abstract: 9 subjects; elbow extension
  *reduced* with gravity compensation (1.8–4.5° maximal reach; 0.1–11.0° reach and
  retrieval). EMG decreased: trapezius 18.2 ± 37.5%, anterior deltoid
  37.7 ± 16.7%, posterior deltoid 32.0 ± 13.9%, biceps 49.6 ± 20.0%.
- **"Runnalls et al. 2019, gravity compensation in stroke"** was not found. The
  Runnalls papers with partial weight support (*Physiol Rep* 2014, PMC4332194;
  *JNER* 2015, PMC4623918) measure corticomotor excitability by TMS and do not
  report posture or task EMG.
- Prange et al. ICORR 2007 (doi:10.1109/ICORR.2007.4428467; 6 stroke patients,
  maximal reach) is described in metadata as "muscle activity decreased while
  range of motion increased with gravity compensation". The full text was not
  reachable (repository returned 403).

## 5. Methods reference

Ellis MD, Lan Y, Yao J, Dewald JPA. Robotic quantification of upper extremity loss
of independent joint control or flexion synergy in individuals with hemiparetic
stroke: a review of paradigms addressing the effects of shoulder abduction
loading. *J Neuroeng Rehabil* 2016;13:95. doi:10.1186/s12984-016-0203-0.
**Full text read.** Methods only, no pooled numbers. It defines the loads as % of
maximum abduction torque (0–100% in 12.5% steps) and notes that earlier work used
% of limb weight.

---

## What a gravity-support test on the model can be compared against

The model is quasi-static: it solves a posture and its muscle activations at one
instant, such as end-reach or glass-at-mouth, with shoulder support set to a
fraction of arm weight.

**Directly comparable** (a static posture or level at a defined instant, support
expressed as a fraction of arm weight, or close to it):

1. **Elbow flexor drive against abduction load at a fixed posture.** Ellis 2017
   (§4i): biceps 0.07 → 0.19 normalised EMG from full support to 50% of maximum
   abduction torque, measured at lift at 90° abduction. This is the cleanest
   static target. The model should show biceps activation falling with support.
   Converting % of maximum abduction torque to % of arm weight needs the
   subject's strength, so compare the direction and the relative change rather
   than absolute load.
2. **End-reach posture with vs without full weight support.**
   - Prange 2009 (§4a), table-height reach, mild patients: elbow 132 ± 8° → 137 ±
     7° at target, shoulder elevation 53 ± 5° → 59 ± 4° at start (support amount
     unstated).
   - Kopke 2025 (§4g): per-subject elbow angle at maximal reach, no support vs
     full limb weight, at 90° abduction. The gap ranges from 15° (P1, 35 → 20) to
     46° (P5, 91 → 45).

   A static model can reproduce end-posture differences. The Kopke numbers come
   from a strapped trunk in a horizontal plane, so in the model the trunk must be
   fixed for that comparison.
3. **Muscle-level direction of change.**
   - Prange 2009: 25–50% EMG reduction in 5 of 6 muscles, with triceps unchanged
     during reach.
   - Iwamuro 2008: biceps down, anterior deltoid marginally down, triceps
     unchanged.
   - Williams 2018: biceps reduction depends on how much elbow extension the
     target needs.

   A model with synergy coupling should show deltoid and biceps falling together
   and triceps roughly unchanged. Magnitudes are not normalised to MVC in Prange
   2009, so only the direction and relative change compare.
4. **Drinking at partial support.** Esser 2025: +13.5% elbow extension in the
   reach phase at 30–40% support, n = 5, mixed pathology. Arnold 2025: trunk
   displacement −12.6% in stroke, with drinking pooled with other ADLs. These
   match the MHH task and a partial support fraction, but they are small, mixed
   cohorts reported as percentage changes, and they do not isolate the
   glass-at-mouth instant. Use them as a sign check, not as a fitting target.

**Not directly comparable:**

- **Work area** (Sukal 2007, Ellis 2008/2009, Esser 2025 reachable area) is the
  envelope of a slow circular sweep: many postures at a fixed 90° abduction. A
  single-posture model would need a full workspace sweep at each load to compare,
  and it lies outside the drinking task.
- **Velocity, movement time, smoothness, path ratio** (Ellis 2017 velocity, Prange
  2009 movement time, Iwamuro jerk, Arnold path ratio) are dynamic.
- **Endurance** (Esser 2025 hold time) depends on fatigue.
- **Training effects** (Ellis 2009 RCT, TRO 2009, Krabben 2012) are changes after
  weeks of therapy, not the immediate effect of support.
- **ROM during isolated single-joint movements** (Esser 2025, Arnold 2025
  individuation) are maximal-effort, non-task excursions.

## Paywalled or blocked: fetch manually

| Paper | DOI | Where it is free |
|---|---|---|
| Sukal, Ellis, Dewald 2007, *Exp Brain Res* 183:215 | 10.1007/s00221-007-1029-6 | PMC2827935 (author manuscript; blocked here by reCAPTCHA) |
| Ellis, Sukal, DeMott, Dewald 2008, *NNR* 22:321 | 10.1177/1545968307313509 | PMC2826208 (author manuscript; blocked) |
| Beer, Ellis, Holubar, Dewald 2007, *Muscle Nerve* 36:242 | 10.1002/mus.20817 | PMC2866301 (author manuscript; blocked) |
| Iwamuro et al. 2008, *Arch Phys Med Rehabil* 89:2121 | 10.1016/j.apmr.2008.04.022 | paywalled |
| Beer, Dewald, Dawson, Rymer 2004, *Exp Brain Res* 156:458 | 10.1007/s00221-003-1807-8 | paywalled |
| Prange et al. 2009, *J Electromyogr Kinesiol* 19:e40 (healthy elderly) | 10.1016/j.jelekin.2007.08.001 | paywalled |
| Prange et al. 2007, ICORR, maximal reach with gravity compensation in stroke | 10.1109/ICORR.2007.4428467 | TU Delft / Twente repositories (403 from here) |
