# Literature review: a stroke-compliant musculoskeletal arm

Scope: what exists on simulating the post-stroke (hemiparetic) upper limb, what
evidence there is to parameterise each deficit, and how a model can be validated.
Searched 2026-11-18. **Depth varies:** entries marked *(abstract)* were read at
abstract level only; *(full text)* were read in full. Numbers quoted below are
only those actually read; strength values still have to be pulled from full texts.

---

## 1. What already exists

| Work | What it models | Impairment representation | Validation | Gap relative to us |
|---|---|---|---|---|
| Kopke, Hargrove & Ellis 2021, *JNER* 18:134 [[1]](#refs) *(full text)* | OpenSim shoulder model, isometric dual-task (abduction load + rotation torque) | **Weakness:** all 18 shoulder/elbow muscle segments capped at 25/50/75% of max force. **Hypertonia:** activation floor of 10–20% on all muscles | 12 chronic stroke (FMA 26.9 ± 8.4) vs 12 controls, isometric torques, group means | Isometric only; uniform weakness; no movement. Key result: weakness alone did not reproduce the paretic performance drop; co-activation did. |
| Sketch, Simpson, Crevecoeur & Okamura 2017, bioRxiv [[2]](#refs) *(full text, intro)* | 2-DOF planar arm, near-optimal feedback control | Abnormal joint coupling, internal-model noise, muscle weakness | Qualitative comparison to reported stroke reach features | Not musculoskeletal; planar. Key result: **unmodelled abnormal coupling** perturbed reaches most; weakness and noise had little effect. |
| Faity, Barradas, Schweighofer & Mottet 2024, *J Neurophysiol* [[3]](#refs) *(abstract)* | 3-DOF upper body, optimal control, reaching | Shoulder strength deficit induced in healthy people with dumbbells | 20 healthy participants, motion capture + inverse dynamics | Healthy, induced weakness only. Key result: a **force-reserve cost** (nonlinear penalty on activation near maximum) predicted both trunk compensation and joint torques; forward trunk displacement preserved ~40% shoulder strength reserve. Same group, *Sci Rep* 2021 [[4]](#refs): reserve rises from 25 to 40% of max torque via trunk flexion/rotation. |
| Al Borno, Hicks & Delp 2020 [[5]](#refs) *(abstract)* | OpenSim upper extremity, optimal control, point-to-point reaching | None (healthy); synergy-constrained control | Healthy reaching | Healthy only, but it is the template for predictive musculoskeletal reaching. |
| SpasticMyoElbow, Yu et al. 2024, arXiv [[6]](#refs) *(abstract)* | Elbow model + robot, constant-velocity stretch test | Stretch-reflex controller; velocity + length fibre feedback fits joint resistance best | Synthetic data only, no patients | Elbow only, passive stretch only, no patient validation. Platform unconfirmed (name suggests MyoSuite's MyoElbow). |
| Chavarrías et al. 2025, ICORR [[7]](#refs) *(abstract)* | Knee + exoskeleton digital twin, RL torque control | Differentiable velocity-dependent stretch reflex | Simulation only | Lower limb; shows the "test an exoskeleton on a spastic model" use case. |
| Coprocessor Actor Critic, 2024, arXiv [[8]](#refs) *(abstract)* | MyoSuite reaching + cortical model of a stroke patient | Impairment in the brain model, not the musculoskeletal one | Simulation only | Shows MyoSuite reaching used for stroke questions; impairment not muscular. |
| Green et al. 2022, *Multibody Syst Dyn* [[9]](#refs) *(abstract)* | OpenSim arm + Kinarm robot, closed chain | None | 1 subject | Robot-interaction testbed framing; no impairment. |
| Yuan, Androwis & Zhou 2026, arXiv [[10]](#refs) *(abstract)* | RL gait, unilateral weakness 75/50/25% | Uniform per-leg strength scaling | Simulation only | Lower limb; same uniform-weakness simplification as above. |
| post-stroke-sym, SimTK [[11]](#refs) *(abstract)* | OpenSim Moco predictive gait | Unilateral weakness | — | Gait, not arm. |

**Conclusion on novelty (2026-11-19).** Predictive simulation with stroke deficits
is established for **gait**, and isometric shoulder modelling exists for the arm.
We found **no** musculoskeletal model of the hemiparetic arm that combines several
literature-anchored deficits (non-uniform weakness, flexor synergy, spasticity,
co-contraction) and is validated against **patient movement**. The 2024–2026 check
below found nothing that changes this; each deficit alone has partial precedents.

### 1b. Novelty check, 2024–2026 (2026-11-19)

Run with an external research tool from a prompt describing our contribution.
**Not verified by us:** the tool did not report which papers it read in full, and
the citations new to this review (Jones 2026, Lyu 2025, Li 2025, Ang 2017, Choi
2023, Huang 2024, Jose 2024, Faity 2026, Chen 2023, Ratschat 2023, de-la-Torre
2024, Denizdurduran 2022) must be checked for existence and content before they
are cited. Its date range excluded Kopke 2021 and Sketch 2017 (table above), which
remain our closest precedents for the arm.

| Work | Deficits | Level | Patient validation | Controller | Overlap |
|---|---|---|---|---|---|
| Jones et al. 2026, BioRob | weakness (lower max force, one side) | muscle (MyoAssist, MyoSuite family) | none, simulated gait | continual deep RL | partial: MyoSuite-family impairment, but leg, one deficit, muscle loss and neural drive not separated, not fitted to measured strength |
| Chavarrías et al. 2025, ICORR [[7]](#refs) | spasticity (differentiable stretch reflex) | muscle | none, simulated knee | deep RL torque control | partial: spasticity + exoskeleton, but knee, no patients; reports ~10.6% joint-torque reduction under spasticity |
| Lyu et al. 2025, ICORR | weakness (weakened muscle forces) | muscle (MyoSuite hand) | none (healthy video) | imitation learning | partial: virtual exoglove compensation, no stroke validation |
| Ang 2017, dissertation | spasticity (tonic stretch reflex threshold) | muscle (arm) | 15 patients, MAS | inverse dynamics | partial: patients, but assessment, not forward simulation; activation–EMG r = 0.707 |
| Li et al. 2025, *Front Neurosci* 19:1737407 *(full text, checked)* | co-contraction (sEMG CCI, Bandini 2023 method, 4 pairs incl. TRL/BB), interjoint coordination | sEMG + IMU + musculoskeletal model | 65 chronic stroke | inverse dynamics + ML | partial: patient measures we could target; descriptive, not a forward model; trunk compensation the dominant predictor of dysfunction |

Near-misses: Green 2022 (arm–robot OpenSim, healthy) [[9]](#refs); Chen 2023
(digital-twin patient evaluation, motor-control model not muscle deficits);
Ratschat 2023 (exoskeleton kinematic twin, no impairment); de-la-Torre 2024
(synthetic spasticity data via OpenSim, no patients); Denizdurduran 2022 (MPC + RL
arm control, healthy); Wang et al. 2022 (MyoSuite platform, no stroke deficits).

**Verdict.** No single deficit is new; the combination is. Claim novelty on:
four separable, switchable muscle-level deficits in a MyoSuite arm; one controller
for healthy and impaired; per-deficit ablation; validation against chronic
hemiparetic patients with kinematics *and* 12-muscle EMG on a functional task.
(Not "severe": the MHH score is a 20-point partial FMA, see `decision.md`.)
Proposed wording, to be revised so it does not overreach against Kopke 2021:

> We present the first MyoSuite arm model in which post-stroke weakness, antagonist
> co-contraction, flexor synergy and spasticity are implemented as independent,
> switchable muscle-level modules driven by a single controller, and validated
> against motion capture and EMG from chronic stroke patients during a functional
> drinking task, with per-deficit ablation.

**What reviewers will expect (from the check; adopt after verifying):**
- Spasticity as a differentiable stretch reflex (Chavarrías 2025), so a learned
  controller can train through it.
- Severity framing: **withdrawn.** The MHH 16–20 is out of 20 (partial FMA), not
  66, so the "severe" band (16–31/66, Huang 2024) does not apply; severe patients show longer movement time, lower peak velocity,
  more shoulder abduction and trunk compensation than mild (Choi 2023).
- Drinking Task Assessment kinematic measures (smoothness, trunk displacement,
  elbow extension, shoulder abduction), which correlate with FMA and ARAT
  (Jose 2024; Alt Murphy 2011).
- Trunk compensation as a primary validation target (Li 2025; Faity 2026: reduced
  when arm weight is lightened).

### 1c. Numbers for the model, extracted 2026-11-19

From a second research-tool pass (a prompt asking for values with source
locations), then checked here. **Status:** *verified* = we read the passage in the
full text; *title/design only* = paper exists and design/n confirmed, number not
seen by us; *unverified* = from the tool only. Only *verified* numbers may set a
model parameter or be cited without rechecking.

**The tool made one clear error:** it called Kopke 2021 a purely experimental
study. The full text (Europe PMC, checked) has both: 14 recruited, 12 analysed
chronic stroke (FMA-UE 26.9 ± 8.4) and 12 controls; *and* an OpenSim shoulder
model with all 18 muscle segments capped at 25/50/75% strength and an activation
lower bound of 10/20% for hypertonia. "A simulated strength of 25% generated
simulated torques that reflected paretic arm performance"; "increased
co-activation levels of 20% seemed to follow the paretic arm performance" in the
dual tasks. Our §1 entry stands. It remains the closest arm precedent for the
novelty wording (isometric, shoulder only, uniform weakness and floor).

**PDFs read 2026-11-19** (McCrea 2003, Ellis 2007, Dewald & Beer 2001, Faity 2024,
Chae 2002; `pdfs/`, not tracked). Machine-readable values with source locations:
[`literature_values.csv`](literature_values.csv). **Cohort caveat:** every
literature cohort below is scored on the 66-point FMA-UE (17–56); ours uses a
20-point partial FMA, so severity cannot be matched.

**Weakness**
| Quantity | Value | Source | Status |
|---|---|---|---|
| Peak isometric torque per action, paretic / healthy non-dominant (from Nm/kg) | EE 0.55, EF 0.51, SF 0.49, SE 0.42, ABD 0.44, ADD 0.37, IR 0.59, ER 0.43; pooled 0.191 vs 0.406 Nm/kg (−53%) | McCrea, Eng & Hodgson 2003, *Muscle Nerve* 28:46; Fig. 3 (no table exists), digitised from pixels, bar means reproduce the text's 0.406/0.350/0.191 to ±0.001; 20 chronic stroke, FMA 38.2 ± 19/66, MAS 1.3; postures in Fig. 1 (e.g. elbow 120°, shoulder flexion 45°, abduction 35°) | verified (digitised) |
| Residual strength paretic / non-paretic | EF 0.47, EE 0.33, SF 0.75, SE 0.47, ABD 0.63, ADD 0.44, ER 0.39, IR 0.59 | Dewald & Beer 2001, *Muscle Nerve* 24:273, Table 2 (Nm, sex-pooled means; Fig. 3 agrees); 8 patients, FMA 17–56/66 | verified (table) |
| Note | The two studies disagree on the pattern (McCrea: no proximal–distal or flexor–extensor gradient; Dewald: elbow extension weakest, shoulder flexion strongest), and Dewald's reference is the non-paretic arm, itself ~15% weaker than healthy (McCrea). | | |
| % of normal: shoulder abduction, elbow flexion, wrist extension | 23.6, 25.6, 25.6 | Andrews & Bohannon 2000 | unverified (no PDF) |

**Flexor synergy**
| Quantity | Value | Source | Status |
|---|---|---|---|
| Secondary elbow flexion during maximal shoulder abduction, % of elbow-flexion MVT | **44 ± 11%** at shoulder 20° abduction, elbow 90° (position 4); 67 ± 7 to 83 ± 5% at 75° abduction, 40° flexion, elbow 70–130° | Ellis et al. 2007, *Exp Brain Res* 176:594, Results p.5: **this paper's own result**, not Dewald & Beer's; 11 chronic stroke, FMA 18–49/66 | verified |
| Same, EMG (fraction of session max EMG) at position 4 | biceps 45 ± 9%, brachioradialis 36 ± 8%; triceps lateral 21–28%, long 13–23% (all positions) | Ellis 2007, p.5 | verified: **direct anchor for the synergy coupling matrix** |
| Secondary elbow flexion during maximal abduction (shoulder 80° abd, elbow 90°) | paretic ≈ 0.85, non-paretic ≈ 0.40, controls ≈ 0.44 (read from Fig. 4) | Dewald & Beer 2001, Fig. 4 | verified (figure, approximate). **Healthy arms couple too (~0.4): the stroke excess is ~0.4, not 0.85.** |
| Dual task: elbow torque vs required abduction (25→75% max) | flexion 50 ± 8 → 76 ± 7%; extension 32 ± 13% → net flexion 7 ± 15% (position 2) | Ellis 2007, p.5 | verified |
| Abductor share of shoulder power in forward reach | 14.6% paretic vs 1.6% control | McCrea, Eng & Hodgson 2005 | unverified (no PDF) |

**Co-contraction**
| Quantity | Value | Source | Status |
|---|---|---|---|
| Antagonist / agonist RMS, isometric wrist (5 s) | extension: 0.63 ± 0.47 paretic vs 0.19 ± 0.11 non-paretic; flexion: 0.55 ± 0.37 vs 0.23 ± 0.12; correlation with FMA −0.64 to −0.70 | Chae et al. 2002, *NNR* 16:241, Tables 1–2; 26 patients, FMA 43 ± 17/66. **Wrist only: no elbow data.** | verified (table) |
| Activation floor reproducing paretic dual-task performance | 20% (10% ≈ controls) | Kopke 2021 | verified |
| sEMG CCI during hand-to-mouth, 4 pairs incl. triceps/biceps | method only | Li et al. 2025 | verified (method) |
| Our EMG (elbow, drinking task) | triceps/biceps gain 0.70 stroke vs 0.25 healthy (7 / 14 subjects) | this project | the ratio is similar in size to Chae's wrist values (different joint and task: consistent, not a validation) |

**Spasticity**
| Quantity | Value | Source | Status |
|---|---|---|---|
| Reflex excitation | E(t) = C + G_l·R_l + G_v·R_v + G_f·R_f, E ≤ 1; C = supraspinal drive; reflexes on LHB, SHB, BRD; thresholds l_t = l₀ + λ_l·l_r, v_t = λ_v·v_max; best hybrid length+velocity fit G = 2, λ = 0.35; delay 30 ms (Koo & Mak 2006) | SpasticMyoElbow, Yu et al. 2024, arXiv:2412.04700, Eq. 1, Table I; MyoSuite elbow-exoskeleton model | verified |
| Differentiable spasticity coefficient per MAS level (angle, velocity): MAS 1 (0.2, 0.2), 1+/2 (0.3, 0.3), 3 (0.3, 0.5) | | Chavarrías et al. 2025, arXiv:2503.11433 (knee) | unverified |
| Elbow-flexor tonic stretch reflex threshold | 101.4 ± 22.8° (n = 42, FMA 33 ± 12) | Subramanian et al. 2021 (PMC8117272) | unverified |

**Controller**
| Quantity | Value | Source | Status |
|---|---|---|---|
| Force-reserve cost | τ_res,i = 1 − τ_i/τ_max,i (a fraction; the tool's "τ_max − abs(τ)" was wrong); p_i = 1/τ_res,i − 1 = τ_max,i/(τ_max,i − τ_i) − 1; P_i = τ_max,i·p_i; C_res = Σ τ_i² + w Σ P_i; **w = 10.6** (leave-one-out; search 10⁰–10⁴ then 10.6–10.8). Static final posture, 3-DOF sagittal (hip, shoulder, elbow), solved by sweeping the hip angle 0–π in π/1000 steps; τ_max for hip/elbow from height/weight and age/sex strength ratios; R 4.2.2 + pracma. | Faity et al. 2024, *J Neurophysiol* 132:470, Eqs. 1–8, Methods p.473–474 | verified |
| Lightening the arm reduces trunk compensation in stroke | 154.3 ± 76.3 → 136.1 ± 69.5 mm (−13%, n = 14); weighting the arm in healthy +106% | Faity et al. 2026, *NNR* | verified |

**Trunk strength and the glass (second search pass, 2026-11-19)**
| Quantity | Value | Source | Status |
|---|---|---|---|
| Seated isometric trunk torque, Nm/kg body weight (flexion, extension, lateral bending L/R, axial rotation L/R) | men 1.15, 1.74, 0.95, 0.91, 0.74, 0.64; women 1.05, 1.63, 1.00, 0.86, 0.66, 0.66 | Pan et al. 2025, *Eur J Med Res* (PMC12150468): 61 men + 61 women **aged 20–35** (men 24.5 ± 2.3 y, 73.4 kg), seated with shoulders and pelvis fixed, BioniX Sim3 Pro; spinal reference level not stated | verified. Young adults: an upper bound for our older cohort (MHH healthy 47 ± 15 y). The research tool reported only the men's values and omitted the age range. |
| Seated isometric trunk flexion / extension torque by age and sex (Nm, mean (SD)), about an axis through L5, pelvis and thorax strapped, upright | men 40–49: 127 (32) / 290 (91); 50–59: 147 (16) / 339 (76); 60–69: 118 (24) / 268 (73). Women 40–49: 95.0 (18) / 227 (62); 50–59: 81.2 (17) / 186 (58); 60–69: 74.3 (18) / 176 (56). Full table (20–79 y) in `literature_values.csv` | Danneskiold-Samsøe et al. 2009, *Acta Physiol* 197 Suppl 673, Appendix VIII (PDF read); 9–23 per group; no lateral bending or rotation | verified (table) |
| **Conflict:** young men, Pan 2025 (≈ 84 Nm flexion, 127 Nm extension at 73 kg) vs Danneskiold-Samsøe 20–29 y (147, 336 Nm): 1.75–2.6× apart (different devices; Pan's axis not stated). Trunk strength is uncertain by ~2×: results must be reported over that range. | | | |
| Segment inertial parameters (mass % of body mass, CM % of segment length, radii of gyration), male reference 73.0 kg / 1.741 m: head+neck 6.94%, trunk (suprasternale–mid-hip) 43.46%, upper arm 2.71%, forearm 1.62%, hand 0.61% (male segments sum to 100.0%) | | de Leva 1996, *J Biomech* 29:1223, Table 4 (PDF read) | verified (table). MyoArm's right arm matches a ≈ 73 kg male (upper arm 2.00 kg vs 1.98, hand 0.44 vs 0.45; forearm 1.34 vs 1.18); its head is 2.13 kg vs 5.07 and it has no left arm (3.6 kg). |
| Trunk strength after stroke (Tanaka 1997/1998, Bohannon) | | | not obtainable (no PDF) |
| Drinking glass, standardised drinking task | hard-plastic cup 7 cm × 9.5 cm with 100 mL water, 30 cm from the table edge in the midline | Alt Murphy et al. 2012 (*Stroke*), 2018 (*JoVE*), DTA manual 2024 | unverified here (tool quotes); empty-cup mass never reported. **Not the MHH protocol**: U-Limb task 12 says only "a glass", no mass, volume or position (Averta 2021, read). Our hand targets come from the markers, so the position is not needed; the load is an assumption to test by sensitivity. |

**Validation targets (drinking / reach-to-drink)**
| Quantity | Healthy | Severe stroke | Source | Status |
|---|---|---|---|---|
| Total movement time (s) | 4.74 ± 0.94 | 11.73 ± 3.02 | Choi et al. 2023, *Front Neurol* (bottle reach-and-grasp; severe FMA 22.0 ± 3.0, **subacute: 2.4 ± 1.8 months**) | verified |
| Peak hand velocity, reaching (mm/s) | 626.7 ± 136.8 | 340.7 ± 189.1 | Choi 2023, Table 2 | verified |
| Movement units (smoothness) | 4.0 | 12.1 ± 4.0 | Choi 2023 | unverified (not checked) |
| Trunk displacement, drinking (mm) | 26.7 ± 16.8 | moderate 77.2 ± 48.6 (no severe group) | Alt Murphy et al. 2011, *NNR* 25:71 | unverified |
| Trunk displacement and elbow–shoulder coordination are the dominant predictors of upper-limb dysfunction | | | Li et al. 2025 | verified |
| "Severe" band FMA-UE 16–31 | | | Huang et al. 2024, *Clin Biomech* | abstract level |

Caveat for validation: published severe groups (Choi FMA 22, subacute) are milder
and earlier than our patients (chronic; severity on the 66-point scale unknown, see below); drinking-task normative trunk
values come from mild/moderate cohorts. Our own 18 healthy subjects remain the
primary reference.

**Dataset (found here, not by the tool):** Averta et al. 2021, PMC8212873, full text
read. MHH stroke group β: 20 patients, partial FMA 17.8 ± 2.1 out of 20, 12 right-arm
affected; kinematics and EMG are separate experiments (P2 vs P3); task list in the
paper's Table 7; no MVC trials described; per-patient clinical data in
`Patients_details_MHH_extended.doc` inside the Dataverse `MHH.rar`. MHH data
authors: Eike Jakubowitz and Alina Obermeier, Laboratory for Biomechanics and
Biomaterials, Department of Orthopaedic Surgery, Hannover Medical School. Details:
`decision.md`. Still unknown: why S19–S21 EMG is ~100× (ask them if the patient
file or MHH ReadMe does not explain).

## 2. Evidence for each deficit

### Weakness
- Strength loss after stroke is **task-dependent**: elbow flexion strength rises and
  elbow extension strength falls as shoulder abduction effort increases (Beer, Given
  & Dewald 1999, *Arch Phys Med Rehabil*) [[12]](#refs) *(abstract)*. Weakness is not
  a fixed per-muscle factor independent of the rest of the arm; part of it is
  synergy.
- Per-action isometric strength of paretic vs non-paretic vs control arms for eight
  shoulder/elbow actions: McCrea, Eng & Hodgson 2003, *Muscle Nerve* [[13]](#refs).
  **Numbers not yet extracted** (full text not reachable from here).
- Uniform weakness alone under-explains the deficit: Kopke 2021 [[1]](#refs), Sketch
  2017 [[2]](#refs).

### Flexor synergy (abnormal shoulder–elbow coupling)
- Driving the shoulder abductors couples involuntary elbow flexion (and wrist/finger
  flexion) in moderate–severe chronic stroke (Dewald & Beer 2001, *Muscle Nerve*
  24:273) [[14]](#refs) *(cited via later work)*.
- The coupling grows with abduction load and shrinks the reachable workspace
  (Sukal, Ellis & Dewald 2007) [[15]](#refs); work area measured from no load to 2×
  arm weight (Ellis et al. 2008); reaching velocity 30% slower when lifting at 50%
  abduction strength vs arm supported, flexion-synergy activation median 0.07 → 0.19
  (2017 study, 26 participants) [[15]](#refs) *(abstract)*.
- Wrist/finger flexion involuntarily coupled to shoulder/elbow effort (Miller &
  Dewald) [[15]](#refs).
- ~~Our cohort (FMA 16–20) is squarely in the range where synergy dominates~~:
  withdrawn 2026-11-19. Our 16–20 is out of 20, not 66; the Dewald-lab cohorts
  (FMA 17–56/66) cannot be ranked against ours.

### Spasticity
- Definition: velocity-dependent increase in tonic stretch reflexes (Lance 1980).
- Model form: stretch reflex with muscle-fibre **velocity and length** feedback fits
  passive elbow resistance better than force feedback (SpasticMyoElbow) [[6]](#refs);
  NEUSPA adds inputs to the spinal loop and was checked against 2 post-stroke patients
  [[16]](#refs) *(abstract)*; a 2025 review covers neuromusculoskeletal spasticity models
  for stroke, CP and SCI [[16]](#refs).
- Upper-limb stroke spasticity models are few; gait/CP models are more mature.

### Co-contraction / hypertonia
- An activation floor of 10–20% on all muscles reproduced the paretic dual-task
  performance drop where weakness did not (Kopke 2021) [[1]](#refs). Elevated
  antagonist co-activation is a candidate primary mechanism, not a minor one.

### Trunk compensation
- Optimal control with a **force-reserve** cost predicts trunk compensation under
  shoulder weakness (Faity 2024) [[3]](#refs). This links our measured trunk lean
  (stage 3/4: 2.8° stroke vs 1.6° healthy during reach) directly to a testable
  control hypothesis.

## 3. Validation resources

- **MHH kinematics** (have): 7 chronic stroke (partial FMA 16–20/20; S5, S14 excluded) + 18 healthy, right arms, drinking
  task; stage-3 model-free angles and stage-4 IK.
- **MHH EMG** (do not have yet): released with U-Limb for the MHH groups, 12 bipolar
  channels at 2,000 Hz: deltoid (clavicular), biceps, triceps, flexor digitorum
  superficialis, extensor digitorum, brachioradialis, FCU, ECU, pronator teres,
  FCR, abductor pollicis brevis, abductor digiti minimi [[17]](#refs) *(full text)*.
  Stored under IDs H5/P3 (kinematics: H4/P2), so whether EMG and kinematics come from
  the same subjects and sessions, and are synchronised, must be checked. If they
  are, EMG validates muscle-level behaviour: synergy (biceps with deltoid),
  co-contraction (biceps with triceps), wrist/finger flexor coupling.
- **Literature torque data**: per-action strength (McCrea 2003), coupling torques
  (Dewald & Beer 2001), work-area vs abduction load (Sukal 2007, Ellis 2008).

## 4. Implications for the model

1. **Weakness**: fit per-muscle strength to measured per-action strength deficits
   (not hand-picked groups); keep muscle-loss and neural-drive forms separate.
2. *(Premise withdrawn 2026-11-19: our FMA is a 20-point partial score.)* **Flexor synergy may be the dominant mechanism** for this cohort and must be in
   the model; weakness alone is repeatedly insufficient [[1]](#refs) [[2]](#refs).
3. **Co-contraction** as an activation floor is the simplest literature-backed form.
4. **Spasticity**: velocity + length stretch reflex; the drinking task is slow, so its
   contribution may be small; test, don't assume.
5. **Controller**: the impaired arm needs a "brain" to perform the task. Use the
   same objective for healthy and impaired (effort, or force-reserve per Faity 2024),
   validate it on healthy subjects first, then add deficits and test whether motion
   moves towards the patients. Comparing the two costs is itself a result.

---

## References <a name="refs"></a>

1. Kopke JV, Hargrove LJ, Ellis MD (2021). Coupling of shoulder joint torques in individuals with chronic stroke mirrors controls, with additional non-load-dependent negative effects in a combined-torque task. *J NeuroEng Rehabil* 18:134. https://pmc.ncbi.nlm.nih.gov/articles/PMC8425046
2. Sketch SM, Simpson CS, Crevecoeur F, Okamura AM (2017). Simulating the impact of sensorimotor deficits on reaching performance. bioRxiv 139857. https://www.biorxiv.org/content/10.1101/139857
3. Faity G, Barradas VR, Schweighofer N, Mottet D (2024). Force reserve predicts compensation in reaching movement with induced shoulder strength deficit. *J Neurophysiol*. Preprint: https://www.biorxiv.org/content/10.1101/2024.03.28.587142
4. Faity G et al. (2021). The reserve of joint torque determines movement coordination. *Sci Rep*. https://nature.com/articles/s41598-021-02338-4
5. Al Borno M, Hicks JL, Delp SL (2020). The effects of motor modularity on performance, learning and generalizability in upper-extremity reaching: a computational analysis. https://pmc.ncbi.nlm.nih.gov/articles/PMC7328389
6. Yu H, Huang Z, Li Y, Guo X, Crocher V, Carlucho I, Erden MS (2024). SpasticMyoElbow: physical human-robot interaction simulation framework for modelling elbow spasticity. arXiv 2412.04700. https://arxiv.org/abs/2412.04700
7. Chavarrías A, Rodriguez-Cianca D, Lanillos P (2025). Adaptive torque control of exoskeletons under spasticity conditions via reinforcement learning. ICORR. https://arxiv.org/abs/2503.11433
8. Coprocessor Actor Critic: a model-based RL approach for adaptive brain stimulation (2024). arXiv 2406.06714. https://arxiv.org/pdf/2406.06714
9. Green et al. (2022). Closed-chain musculoskeletal arm–Kinarm model in OpenSim. *Multibody Syst Dyn*. https://link.springer.com/article/10.1007/s11044-022-09847-8
10. Yuan Y, Androwis G, Zhou X (2026). Gait asymmetry from unilateral weakness and improvement with ankle assistance: an RL-based simulation study. arXiv 2602.18862. https://arxiv.org/abs/2602.18862
11. post-stroke-sym (SimTK project): predictive gait with simulated post-stroke impairments. https://simtk.org/projects/post-stroke-sym
12. Beer RF, Given JD, Dewald JP (1999). Task-dependent weakness at the elbow in patients with hemiparesis. *Arch Phys Med Rehabil*.
13. McCrea PH, Eng JJ, Hodgson AJ (2003). Time and magnitude of torque generation is impaired in both arms following stroke. *Muscle Nerve*. https://pmc.ncbi.nlm.nih.gov/articles/PMC3524262
14. Dewald JP, Beer RF (2001). Abnormal joint torque patterns in the paretic upper limb of subjects with hemiparesis. *Muscle Nerve* 24:273–283.
15. Dewald-lab work on abduction loading: Sukal TM, Ellis MD, Dewald JP (2007); Ellis MD et al. (2008); Miller LC, Dewald JP; review by Hill & Dewald (2020). Entry points: https://pmc.ncbi.nlm.nih.gov/articles/PMC2827935, https://www.frontiersin.org/journals/human-neuroscience/articles/10.3389/fnhum.2020.590198/pdf
16. NEUSPA and neuromusculoskeletal spasticity-model review (2025). https://www.preprints.org/manuscript/202508.1608/download/final_file
17. Averta G et al. (2021). U-Limb: a multi-modal, multi-center database on arm motion control in healthy and post-stroke conditions. *GigaScience* 10:giab043. https://pmc.ncbi.nlm.nih.gov/articles/PMC8212873
