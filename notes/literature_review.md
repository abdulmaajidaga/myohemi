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

**Conclusion on novelty (provisional).** Predictive simulation with stroke deficits
is established for **gait**, and isometric shoulder modelling exists for the arm.
We found **no** musculoskeletal model of the hemiparetic arm that combines several
literature-anchored deficits (non-uniform weakness, flexor synergy, spasticity,
co-contraction) and is validated against **patient movement**. The closest are
Kopke 2021 (isometric, uniform weakness + co-activation) and Sketch 2017 (planar,
non-musculoskeletal). A full-text check of the 2024–2026 literature is still needed
before claiming novelty in a paper.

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
- Our cohort (FMA 16–20) is squarely in the range where synergy dominates (the
  Dewald-lab cohorts span FMA 18–49).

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

- **MHH kinematics** (have): 9 stroke (FMA 16–20) + 18 healthy, right arms, drinking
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
2. **Flexor synergy is likely the dominant mechanism** for FMA 16–20 and must be in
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
