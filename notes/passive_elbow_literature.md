# Passive elbow moment: published evidence vs MyoArm (2026-12-17)

Question: is MyoArm's passive elbow *extension* moment realistic? With the shoulder
elevated about 90°, the model gives -5.8 / -6.8 / -7.3 Nm at 70 / 90 / 110° elbow
flexion. TRIlong supplies about -5.8 Nm of that. At the drinking posture (elbow about
130°, elevation about 70°) it gives -4.6 to -5.2 Nm.

Conventions used here: elbow flexion angle, 0° = full extension. Moment sign is stated
as "extension moment" (it resists flexion) or "flexion moment". Confidence tags:
**FT** = number read from the full text, **FIG** = read off a figure, **ABS** = abstract
only, **QUAL** = qualitative statement only. Anything not verified is marked CHECK.

## Sources

### 1. Kodek & Munih 2003: the only healthy study that varies shoulder angle (most relevant)
- Kodek T, Munih M. Quantification of shoulder and elbow passive moments in the sagittal
  plane as a function of adjacent angle fixations. *Technol Health Care* 11:89-103 (2003).
  DOI: not found (CHECK).
- Population: 6 healthy right-handed men, 25-39 y, 64-77 kg. One subject was measured
  on 6 separate days.
- Method: an industrial robot moved the hand slowly (elbow ≤0.3 rad/s) in the sagittal
  plane. The subject was fully relaxed, and EMG was checked on one trial. Passive moment
  = -G(q) - Jᵀh, where gravity G comes from literature segment masses (the authors call
  this the main error source). Values are absolute, not zeroed. The curves include
  hysteresis, and the elastic part is the loop mean.
- Angles: elbow moved about 0-110° flexion. The shoulder was fixed at q1 = -69, -40, -16,
  +10 and +36°, measured from the horizontal, positive upward (Fig. 1). The shoulder
  flexion equivalent is roughly 90°+q1, so about 21-126° (CHECK convention).
- Values (**FIG**, Fig. 7, one subject; read off the plot to ±0.3 Nm):
  - Shoulder low (q1 = -69/-40°): elbow moment -1 to +2 Nm over 0-105°.
  - Shoulder at or above horizontal (q1 = -16/+10/+36°): rises from about 1-2 Nm at
    20-50° to about **3.5-4.1 Nm at 90-105° flexion** (upper, ext→flex branch). The loop
    mean is somewhat lower.
  - Positive means the moment resists flexion, i.e. an extension moment. The authors
    note their sign is opposite to other studies.
- Fig. 9 (6 subjects, shoulder q1 ≈ -63°, i.e. arm low) (**FIG**): -1 to +2.6 Nm over
  0-110°, with a spread of about 3.5 Nm between subjects.
- SD of the elbow moment across days: 0.4-1.1 Nm (Table 1, **FT**). The text confirms a
  "large passive moment adjacent angle dependency" for the elbow (**FT**), i.e. the
  biarticular effect is real.
- **Bearing on the model:** at a comparable or higher shoulder elevation and elbow
  90-105°, this subject is at about 3.5-4 Nm. The model is at 6.8-7.3 Nm, about 1.7-2×
  higher. This is one subject, and his maximum flexion was about 105-110° (the robot's
  workspace limit), so it says nothing about 130°.

### 2. Wiegner & Watts 1986: normal elbow stiffness and neutral angle
- Wiegner AW, Watts RL. Elastic properties of muscles measured at the elbow in man:
  I. Normal controls. *J Neurol Neurosurg Psychiatry* 49:1171-1176 (1986).
  DOI 10.1136/jnnp.49.10.1171 (CHECK).
- 19 normal subjects, torque motor (**ABS**).
- Passive stiffness: **0.40-1.8 Nm/rad**, correlated with upper-arm volume (r = 0.85).
  The relaxed "neutral" (zero-torque) elbow angle is **107 ± 10°**.
- Not available from the abstract: the angle convention (included angle or flexion
  angle), the shoulder posture, and the angle range (all CHECK; the full text is a
  scanned PDF that could not be fetched).
- **Bearing:** over a ±40° excursion from neutral, this stiffness gives only about
  0.3-1.3 Nm. The model's slope from 70 to 110° is about 2.1 Nm/rad, which is not far off.
  The mismatch is the **offset**: the model is already at -5.8 Nm at 70°, so its
  zero-moment angle with the shoulder elevated lies far into extension.

### 3. Ellis et al. 2023: chronic stroke, paretic vs non-paretic, shoulder abducted 90°
- Ellis MD, Gurari N, Gerritsen NTA, Lee SM, Wang A, Dewald JPA. *Physiol Rep*
  11:e15691 (2023). DOI 10.14814/phy2.15691. **FT** (TU Delft open-access PDF).
- 9 chronic hemiparetic stroke patients, both arms measured (non-paretic missing in 2).
- Posture: shoulder abducted 90° and rotated 45° from the coronal plane; Biodex chair,
  forearm in a cast on a 1-DOF robot.
- Angles: included elbow angle 90-150° (= **90-30° flexion**), moved at 6°/s and held.
- Values: torque was **zeroed at rest at 90° (included)**, so all values are relative to
  that point. Mean over all angles: **1.63 ± 1.49 Nm paretic vs 0.82 ± 0.88 Nm
  non-paretic**. Torque rose with extension, i.e. it resisted extension (flexor stretch).
  Per-angle values are given only in Fig. 5.
- **Bearing:** the paretic arm shows about 2× more resistance to *extension*. Because of
  the zeroing, the study cannot reveal any absolute extension moment at 90° flexion,
  however large.

### 4. Given, Dewald & Rymer 1995: elbow passive stiffness in spastic hemiparesis
- *J Neurol Neurosurg Psychiatry* 59:271-279 (1995). DOI 10.1136/jnnp.59.3.271 (**ABS**).
- Elbow torque-angle curves were linear. They showed no significant difference in
  passive stiffness between spastic and control arms, or between paretic and
  contralateral arms. Elbow stiffness was much lower than ankle stiffness. No numbers or
  posture are given in the abstract (CHECK).

### 5. Kanade-Mehta et al. 2023: posture-dependent resistance across the workspace (QUAL)
- Kanade-Mehta P, Bengtson M, Stoeckmann T, McGuire J, Ghez C, Scheidt RA. *J NeuroEng
  Rehabil* 20 (2023). DOI 10.1186/s12984-023-01285-7. **FT** (via PMC10693118).
- 10 stroke patients and 9 controls. Shoulder abducted 75-90° with the arm supported
  against gravity; horizontal-plane robot; 18+ hand locations across the passive range.
- In controls, steady-state hand forces were "invariantly small" at all locations.
  Stroke arms showed larger posture-dependent "bias forces" near the workspace boundary,
  accompanied by elevated EMG, i.e. **partly neural rather than purely passive**.
  Numbers appear only in figures (not extracted).

### 6. Pinter et al. 2010: active elbow strength with the humerus elevated 90° (context)
- Pinter IJ, Bobbert MF, van Soest AJ, Smeets JBJ. *J Electromyogr Kinesiol*
  20:923-931 (2010). **FT**.
- Peak extensor MVC was 58 ± 8 Nm (all subjects) and 77 Nm (men), at **55° flexion**.
- **Bearing:** the model's 5-7 Nm passive moment would be about 10% of extensor MVC in
  that posture. The extensors are also on the descending limb (long fibres) at 110-130°.

### 7. Not obtained (numbers not read; do not cite values)
- Hayes KC, Hatze H. *Eur J Appl Physiol* 37:265-274 (1977), DOI 10.1007/BF00430956.
  Three men; passive elastic and viscous torque are nonlinear in angle. Paywalled.
- Hatze H. *Clin Biomech* 12:128-135 (1997), DOI 10.1016/S0268-0033(96)00058-7.
  A 3-D passive-torque model fitted to the elbow of one 29-year-old man. Paywalled.
- McPherson JG et al. *Exp Brain Res* 237:121-135 (2019),
  DOI 10.1007/s00221-018-5389-x. Shoulder abducted 80°; the passive torque was fitted
  and subtracted but **not reported**. Stroke only (**FT**).
- Musampa NK, Mathieu PA, Levin MF (2007): in stroke, elbow stretch-reflex thresholds
  shift with shoulder angle; in controls they often lie outside the range (**QUAL**).
- Esteki & Mansour 1996 is about the MCP joint of the finger, not the elbow. Lemay &
  Crago 1996 fitted passive limits to data but the equations were not accessed.

### 8. Model side: why TRIlong is large (my computation, not literature)
- myo_sim `myoarm_r_muscle.xml` TRIlong: F0 = 670 N, lmax = 1.8, **fpmax = 1.871**.
  MuJoCo's default fpmax is 1.3. In the MuJoCo muscle model, passive force starts at
  L = 1.0·Lopt.
- Passive force as a fraction of F0 (`mju_muscleBias`) vs OpenSim Thelen 2003
  (ε0 = 0.6, k = 4):

  | L/Lopt | 1.10 | 1.15 | 1.20 | 1.25 | 1.30 |
  |---|---|---|---|---|---|
  | MyoArm TRIlong | 0.058 | 0.132 | 0.234 | 0.365 | 0.526 |
  | Thelen 2003 | 0.018 | 0.032 | 0.052 | 0.080 | 0.119 |

  So TRIlong is about 4.5× Thelen at 1.2 Lopt.
- MoBL-ARMS (Saul et al. 2015, *CMBBE* 18:1445, DOI 10.1080/10255842.2014.916698, **FT**)
  shifted the passive force-length curve so that passive force starts only past **1.15
  Lopt** (Gonzalez et al. 1997). Under that rule, TRIlong at L ≤ 1.15 would give no
  passive force at all.
- I have not checked which normalized lengths TRIlong reaches in the drinking posture.

### Physical plausibility check (reasoning, not a published measurement)
The forearm and hand weigh about 1.5-2 kg, so the maximum gravity moment about the elbow
is about 3 Nm. Suppose a relaxed person sits with the upper arm supported horizontally
forward (shoulder about 90°). The model's passive extension moment exceeds that gravity
moment at every flexion angle from 70 to 110°, so the relaxed forearm would swing well
past vertical toward extension. Running this in-model test against the forearm hanging
roughly vertical would be a cheap falsification check. CHECK against Kodek's raw data,
which already contain this gravity balance.

## Verdict

**Healthy adults, elbow 110-130° flexion with the shoulder elevated 70-90°: a passive
extension moment of about 5-7 Nm is ABOVE the published range, probably by about 1.5-2×.**
- The only direct measurement with an elevated shoulder (Kodek & Munih 2003, one subject,
  read from a figure) gives about 3.5-4 Nm at 90-105° flexion with the shoulder at or
  above horizontal.
- The other healthy data agree: Kodek's six subjects with the arm low were -1 to +2.6 Nm,
  and Wiegner & Watts found a neutral angle near 107° with 0.4-1.8 Nm/rad stiffness.
  Both imply passive moments of only a few Nm in mid-range.
- Evidence strength: **weak to moderate**. There is one healthy study with shoulder
  dependence, n = 1 for the elevated postures and n = 6 for one low posture.
- No study reached 130° flexion with the shoulder elevated, so the drinking posture is an
  extrapolation. Biarticular stretch of TRIlong could legitimately raise the moment
  there, but nothing published supports 5 Nm.
- The model's slope is plausible; its offset is not. The MyoArm TRIlong passive curve
  (fpmax 1.87, onset at Lopt) is much stiffer than the OpenSim and MoBL conventions,
  which is a likely cause.

**Chronic stroke: no evidence of a larger passive *extension* moment at high flexion.**
- Stroke changes mainly appear as resistance to *extension* (flexor side): Ellis 2023
  found 2× more in paretic arms, and Kanade-Mehta 2023 found posture-dependent forces.
  These changes are partly neural (tonic EMG, shoulder-abduction coupling).
- Given 1995 found no difference in passive elbow stiffness.
- If anything, flexor hypertonia lowers the net passive extension moment. So 5-7 Nm is
  also unsupported for stroke.
- Evidence strength: **weak**. No stroke study reports absolute passive moments at
  110-130° flexion with the shoulder elevated, and Ellis zeroed torque at 90°.

Implication: treat triceps passive force, and TRIlong in particular, as an
**uncertain, probably too high** parameter. Report sensitivity (e.g. the halved-triceps
run) rather than trusting the default. The cleanest next step is an in-model
replication of the Kodek protocol: same shoulder fixations, elbow 0-110°, compare with
Fig. 7.

## Addendum (2026-12-17): Kodek protocol run on the model
`python -m myohemi.analysis.check_passive_kodek` (sagittal plane, rotation 0, reference subject).
Model extension moment at elbow 90–110°, shoulder flexion 21/50/74/100/126°: 1.4–2.8 / 2.6–3.9 /
4.3–5.3 / 6.9–7.4 / 9.9–10.2 Nm. Versus Kodek's ≈3.5–4.1 Nm (one subject, shoulder at or above
horizontal): ≈1.2–1.3× at 74°, ≈1.8× at 100°, ≈2.5× at 126°. Decision: core unchanged for the sip
(≈70° elevation); excess documented for postures above the horizontal (decision.md §15).
