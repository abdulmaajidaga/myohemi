# Novelty and related-work audit, paper v2 (2026-12-18)

Scope: novelty and "first"-type claims in `paper/v2/intro.tex`, `discussion.tex` and
`abstract.tex`, checked against 2015–2026 literature on stroke upper-limb
musculoskeletal simulation, simulated flexor synergy or coupling, predictive stroke
reaching, simulated patients for exoskeleton testing, patient digital twins,
assistive-device simulation benchmarks, and uses of U-Limb / MHH data.

Sources searched: the Europe PMC REST API (about 15 Boolean queries), Crossref
bibliographic search, the arXiv API, Semantic Scholar (works citing U-Limb), and web
search. **Every DOI below resolves:** Crossref `api.crossref.org/works/<doi>` returned
the record for each one, and the arXiv DOIs (10.48550, registered with DataCite)
resolve through doi.org. The bibliographic details come from those records.
**Read level:** all entries are at abstract level (Europe PMC or arXiv abstract),
except MyoAssist 1.0, whose full text was searched for impairment models and
validation. None was read in full. Check anything you cite against the full text first.

## 1. Verdict on the central novelty sentence

> intro.tex:55–58: "To our knowledge, no openly available musculoskeletal arm combines
> literature-based weakness and flexor synergy with co-contraction, is judged against
> patient movement in a functional task, and accepts an external assistance law"

**The sentence holds.** No work found has all three parts. The closest works each
lack at least two:

| Work | Musculoskeletal arm | Stroke deficits | Judged against patient movement | Takes an assistance law | Open |
|---|---|---|---|---|---|
| Asghari 2018 | planar, 6 muscles | per-muscle "significance factors" **fitted per patient** | yes, 6 patients, path error | no (proposed for rehab planning) | no code found |
| Kopke 2021 | OpenSim shoulder | uniform weakness + activation floor | isometric torques, group level | no | — |
| Sketch 2017 | no (2-DOF torque arm) | coupling, noise, weakness | qualitative | no | — |
| Pan 2024 (Coprocessor AC) | MyoSuite | lesion in a cortical network model | no | stimulation policy | yes |
| Yu 2025 / Chavarrías 2025 | elbow / knee | spasticity | no (synthetic) | yes | partly |
| MyoAssist 1.0 (2026) | MyoSuite incl. upper body | **none** | **no** (stated as future work) | yes, standard evaluation outputs | yes |
| Asgari & Crouch 2024 | OpenSim 7-DOF arm | none | no | anti-gravity shoulder torque 0–100% | — |

Wording to keep: the combination is new. No single part is. Do not write "first".

## 2. Claims at risk, by file:line

1. **intro.tex:43–55**: "Models of the stroke-impaired arm itself are fewer, and those
   we found fall short for controller testing in one of three ways … [Kopke; Sketch;
   spasticity models] … In short, the deficits are modelled one or two at a time,
   often uniformly across muscles, and rarely compared with how patients actually
   move."
   **At risk from Asghari, Behzadipour & Taghizadeh 2018 (*Biol Cybern*)**, which is
   not cited. It is a planar **neuro-musculoskeletal** stroke arm (two links, six muscles,
   optimal control), checked **quantitatively** against six patients' movement paths.
   Its stated aim is the one in this paper: "evaluate rehabilitation strategies by
   computer simulations before clinical evaluations". It does fit the paper's
   taxonomy, but only if it is named: it is planar, its impairment parameters are
   **fitted to each patient** (the paper's model fits none), it has no synergy or
   co-contraction and no functional 3-D task, and it takes no device torque. **Cite it.**
   Change the taxonomy sentence so that Asghari is the precedent that *was* compared with
   patients, and the differences are 3-D, no per-patient fit, and the deficits. A 2019
   conference follow-up by the same group exists (Goltapeh, Asghari, Behzadipour,
   ICBME 2019, DOI 10.1109/ICBME49163.2019.9030393; Crossref title only, not read).

2. **discussion.tex:22–23**: "Earlier simulations studied one deficit at a time". This
   is true of the arm works cited (Sketch varied coupling, noise and weakness separately;
   Kopke varied weakness and co-activation separately). But Cicėnas & Daunoravičienė 2026
   (OpenSim elbow, EMG-driven, reduced activation / co-activation / spasticity-like /
   tremor scenarios, healthy EMG) and Ou 2026 (gait: weakness + stiffness + abnormal
   synergy in trajectory synthesis) also exist. Safer: "Earlier **arm** simulations
   compared with patients studied one deficit at a time". Add Asghari 2018.

3. **discussion.tex:107–108** (Relation to prior work): "Earlier stroke arm models
   studied one deficit, or a coupling between two, in isometric or planar settings".
   This needs Asghari 2018 (planar) as a citation. The paragraph should also name
   **MyoAssist 1.0** (see item 4).

4. **intro.tex:108–112 and abstract.tex:6** ("built the result into an open test
   bench", contribution 4). This is not worded as a "first", but a reviewer from the
   MyoSuite community will point to **MyoAssist** (0.1 at ICORR 2025; 1.0 bioRxiv
   2026). It is an open MyoSuite framework for human–device interaction, with
   upper-body support environments, an RL framework, a controller-optimisation
   framework and "standardized evaluation outputs" for comparing controllers. Its full
   text has **no impaired models** and **no patient validation** ("future development
   should strengthen links to experimental and patient data"). **Must cite.** The
   bench's novelty is the **impaired, patient-checked human** with its model card, not
   the human–device simulation framework. Say so, and say whether the bench could plug
   into MyoAssist.

5. **intro.tex:37–42** ("Musculoskeletal simulation can fill part of this space …
   train exoskeleton controllers on models with spasticity [chavarrias2025, yu2025]").
   This is under-cited. **Luo et al. 2024 (*Nature*)** learned an exoskeleton controller
   entirely in a musculoskeletal simulation and transferred it to people. It is the
   standard citation for "simulation can replace early human testing" and supports the
   paper's whole motivation. **Akbas & Sulzer 2019 (ICORR)** is a musculoskeletal
   simulation framework for *impairment-based* exoskeleton assistance after stroke
   (gait; reflex thresholds per patient from patient data), a direct precedent for
   "simulated stroke patient for exoskeleton prescription". It is lower limb, so it
   does not threaten the arm claim. Also relevant: **Asgari & Crouch 2024** (OpenSim
   sweep of anti-gravity shoulder assistance, 0–100%, healthy model; optimum 20–30%),
   which is close to the bench's gravity-support reference laws, and Mosconi et al.
   2023 (Moco human–exoskeleton predictive simulation).

6. **intro.tex:40** ("predictive simulation of healthy reaching is established
   [alborno2020]") and the gait counterpart. `notes/literature_review.md` concludes
   that predictive stroke simulation "is established for gait", but the paper cites no
   gait precedent. Add **Johnson, Bianco & Finley 2022 (*PLOS Comput Biol*)**
   (predictive hemiparetic gait, uniform unilateral weakness) and optionally **Jones et
   al. 2026 (BioRob)** (MyoAssist hemiparesis, unilateral weakness, continual RL). Both
   show the "uniform weakness" simplification that this paper improves on with per-action
   Dewald ratios. **Denayer et al. 2025 (JNER)**, a PRISMA review of predictive
   musculoskeletal simulation covering pathologies and assistive devices, is a good
   umbrella citation.

7. **intro.tex:75–83** (force-reserve controller). **Faity, Mottet, Froger & Delorme
   2026 (*NNR* 40:615)** is not in the bib. In 22 stroke patients and 22 controls,
   lightening the arm reduced nonuse in stroke, and weighting it caused stroke-like
   trunk compensation in controls. The authors interpret this "as predicted by an
   optimal control policy aiming to succeed at the task while keeping a force reserve
   at each joint". It is the **only patient evidence for the force-reserve policy** and an
   **arm-weight experiment in stroke**: support for the controller choice and a possible
   third arm-support check. **Must cite.**
   **Discrepancy:** `notes/literature_review.md:142` gives this paper as "n = 14,
   154.3 → 136.1 mm", but the NNR abstract says 22 patients. Check the full text: it
   may be a subgroup or the 2025 medRxiv version (DOI 10.1101/2025.09.11.25335554).

8. **intro.tex:33** [CHECK] (patient studies are "slow, costly and small"). Verified
   candidates:
   - **Rodgers et al. 2019, *Lancet* (RATULS)**: 770 patients, multicentre, robot
     training not better than usual care at the primary outcome. It shows the scale and
     duration of a definitive trial.
   - **Mehrholz et al. 2018, Cochrane**: a review of robot arm-training RCTs.
   - **Gower et al. 2024, *Front Public Health***: a cost analysis of technological
     versus conventional upper-limb rehabilitation.

   None of the three measures the cost of *controller-development* studies. Cite
   RATULS or Mehrholz for "definitive trials are large and slow", and keep "small" for
   the controller studies already cited (kopke2025, arnold2025, esser2025).

9. **intro.tex:53–55** ("deficits are modelled one or two at a time … rarely compared
   with how patients actually move"). **Hoyle et al. 2026 (JNER)**, a systematic review
   of 36 computational stroke models (neural models), found phenomena "typically
   investigated in isolation, with little integration" and only 23/36 with empirical
   validation. It is a citable source for the general statement, but it covers neural
   models, not musculoskeletal ones.

10. **No conflict found** for: "a linear flexor synergy driven by shoulder-abduction
    effort" in a musculoskeletal arm (no simulated implementation found, 2015–2026);
    validation against the MHH subset of U-Limb (no musculoskeletal or simulation use of
    the MHH drinking data found among about 45 works citing Averta 2021); "no parameter
    fitted to the patients" as a design principle (Asghari 2018 and Waters 2025 both
    fit to patients, which supports the contrast).

## 3. Must-cite works not in `references_v2.bib`

Ranked by how likely a reviewer is to raise them.

1. Asghari 2018: closest stroke-arm musculoskeletal model compared with patients (item 1).
2. Robbins 2026, MyoAssist 1.0 (and Tan 2025, MyoAssist 0.1): open MyoSuite
   human–device bench, healthy only (item 4).
3. Faity 2026 NNR: force reserve and arm-weight manipulation in stroke (item 7).
4. Luo 2024 *Nature*: exoskeleton controller learned in musculoskeletal simulation (item 5).
5. Akbas & Sulzer 2019: simulation framework for impairment-based post-stroke
   exoskeleton assistance (item 5).
6. Johnson, Bianco & Finley 2022: predictive hemiparetic gait with weakness (item 6).
7. Pan et al. 2024 (ICML), Coprocessor Actor Critic: stroke-like reaching in MyoSuite
   via a lesioned brain model. It is the closest MyoSuite + stroke precedent and is
   already in `related_work.md` as "authors unknown" (now resolved). It matters for
   contribution 1's "stroke-impaired version of MyoSuite's MyoArm": the impairment in
   Pan et al. is neural, not muscular.
8. Asgari & Crouch 2024: simulated gravity-assistance sweep (item 5).

Recommended, lower priority: Denayer 2025 (review); Jones 2026; de-la-Torre 2024
SpasticSim (OpenSim upper-limb synthetic spasticity patients, MAS grades, open dataset;
relevant to "spasticity models … checked on synthetic data", intro.tex:51–53);
Cicėnas 2026; Waters 2025 ICORR (optimal feedback controller fitted to 11 stroke
patients, robot tracking; relevant to "patient simulated as an agent", intro.tex:75);
Li et al. 2025 *Bioengineering* / *Front Neurosci* (musculoskeletal inverse analysis of
stroke hand-to-mouth, trunk displacement the main predictor; the closest
functional-task musculoskeletal analysis in patients, inverse rather than predictive);
Hoyle 2026; Durandau 2019 (EMG-driven NMS model for exoskeleton control in stroke,
lower limb); Chen 2023 (digital-twin patient evaluation, motor-control model, ICCPS),
which helps if the paper uses the words "digital twin".

Relevant to the Discussion rather than the novelty:
- **Avni et al. 2026 (bioRxiv)**: in 33 patients followed longitudinally, flexor-synergy
  intrusion predicted function in the subacute stages but **not in the chronic stage**,
  while weakness stayed a predictor. This bears on applying Dewald's synergy gain to
  chronic, mildly impaired MHH patients, and on the finding that the synergy causes the
  lean the patients do not show.
- **Suvada, Dewald & Acosta 2026 (bioRxiv)**: active trunk control further reduces
  paretic reach under abduction loading. Relevant to the trunk-lean discussion
  (discussion.tex:32–48).
- Chishty & Sergi 2024 (bioRxiv): gravity-balancing orthosis design motivated by the
  flexion synergy. Optional.

## 4. U-Limb / MHH data uses found

Semantic Scholar lists about 45 works citing Averta et al. 2021. Abstracts checked:
- **Kanzler et al. 2022, *Sci Rep* 12:7601**: Averta is a co-author; 27 stroke patients;
  a grip-force/velocity task. Probably Zurich or Pisa U-Limb data, not MHH (abstract
  only).
- **Schwarz et al. 2022, *JNER* 19:2**: kinematic core set, 26 stroke patients; a
  Zurich group (abstract only).
- **O'Reilly & Delis 2024, *Exp Brain Res***: muscle networks in a forward pointing task.
  The data source is not stated in the abstract.
- **Ma et al. 2025/2026**: exoskeleton meta-learning (*RA-L*, DOI
  10.1109/LRA.2026.3673986, Crossref not checked) and simulation-trained variable
  impedance (arXiv 2606.06370). These cite U-Limb as a motion source for exoskeleton
  training, with healthy simulation and no impairment.

None uses the MHH drinking subset with a musculoskeletal model. Claiming the "first
musculoskeletal validation on U-Limb MHH" is therefore defensible, but the paper does
not need that claim, and it is not recommended.

## 5. Small corrections to existing notes

- `related_work.md:83`: the Coprocessor Actor Critic authors are Pan, Schrum, Myers,
  Bıyık and Dragan; it is ICML 2024 (PMLR 235:39292–39307).
- `related_work.md:80` and `literature_review.md`: Jones et al. 2026 BioRob is verified,
  DOI 10.1109/BioRob66782.2026.11681004 (Jones, Young, Uhlrich, Pilarski, Dalrymple),
  pp. 543–550.
- `related_work.md:78`: Faity et al. 2026 NNR is verified, DOI 10.1177/15459683261445442,
  40:615–630 (see the n discrepancy in item 7).
- `literature_review.md` §1 calls Lyu et al. 2025 "weakened muscle forces". The arXiv
  abstract (2505.09099) describes a controller for a virtual exoglove learned from
  healthy video, with no explicit impairment. Recheck before citing it as an
  impairment model. The authors are Lyu, Caggiano, Leonetti, Farina and Gionfrida.

## 6. Reference list (all DOIs resolved 2026-12-18)

Closest precedents and must-cite:
- Asghari M, Behzadipour S, Taghizadeh G. A planar neuro-musculoskeletal arm model in post-stroke patients. *Biol Cybern*. 2018;112:483–494. doi:10.1007/s00422-018-0773-y
- Robbins C, Son H, Tan CK, Wang C, van Kanten R, Sartori M, Durandau G, Kumar V, Caggiano V, Song S. MyoAssist 1.0: An open-source framework for neuromechanical simulation of physical human–device interaction. bioRxiv 2026. doi:10.64898/2026.08.25.746839
- Tan CK, Wang C, Lyu S, Hodossy BK, Schumacher P, Wilson EB, Caggiano V, Kumar V, et al. MyoAssist 0.1: MyoSuite for dexterity and agility in bionic humans. ICORR 2025, pp. 437–442. doi:10.1109/ICORR66766.2025.11063089
- Faity G, Mottet D, Froger J, Delorme M. Neuromechanics of nonuse and compensation: implications for rehabilitation after stroke. *Neurorehabil Neural Repair*. 2026;40:615–630. doi:10.1177/15459683261445442
- Luo S, Jiang M, Zhang S, Zhu J, Yu S, Dominguez Silva I, Wang T, Rouse E, et al. Experiment-free exoskeleton assistance via learning in simulation. *Nature*. 2024;630:353–359. doi:10.1038/s41586-024-07382-4
- Akbas T, Sulzer J. Musculoskeletal simulation framework for impairment-based exoskeletal assistance post-stroke. ICORR 2019, pp. 1185–1190. doi:10.1109/ICORR.2019.8779564
- Johnson RT, Bianco NA, Finley JM. Patterns of asymmetry and energy cost generated from predictive simulations of hemiparetic gait. *PLoS Comput Biol*. 2022;18:e1010466. doi:10.1371/journal.pcbi.1010466
- Pan M, Schrum M, Myers V, Bıyık E, Dragan A. Coprocessor Actor Critic: a model-based reinforcement learning approach for adaptive brain stimulation. ICML 2024, PMLR 235:39292–39307. doi:10.48550/arXiv.2406.06714
- Asgari M, Crouch DL. Identifying an optimal anti-gravity assistance level for select functional shoulder movements: a simulation study. bioRxiv 2024. doi:10.1101/2024.09.25.615099

Recommended:
- Denayer M, Alfio E, Díaz MA, Sartori M, De Groote F, De Pauw K, Verstraten T. A PRISMA systematic review through time on predictive musculoskeletal simulations. *J NeuroEng Rehabil*. 2025;22:149. doi:10.1186/s12984-025-01686-w
- Jones ST, Young WMJ, Uhlrich SD, Pilarski PM, Dalrymple AN. Continual reinforcement learning for walking control in a musculoskeletal simulation of hemiparesis. BioRob 2026, pp. 543–550. doi:10.1109/BioRob66782.2026.11681004
- de-la-Torre R, Oña ED, Victores JG, Jardón A. SpasticSim: a synthetic data generation method for upper limb spasticity modelling in neurorehabilitation. *Sci Rep*. 2024;14:1646. doi:10.1038/s41598-024-51993-w
- Cicėnas D, Daunoravičienė K. EMG-driven musculoskeletal modelling framework for virtual simulation of upper limb activation-modulated impairment scenarios. *Medicina*. 2026;62:530. doi:10.3390/medicina62030530
- Waters EL, Azar R, Opong-Duah J, Gaardsmoe S, Johnson A, Mendonca RJ, Cacchione PZ, Johnson MJ. Towards an optimal model of post-stroke sensorimotor control. ICORR 2025, pp. 1313–1319. doi:10.1109/ICORR66766.2025.11063066
- Waters EL, Johnson MJ. Can an optimal control model capture tracking kinematics? Insights from healthy and post-stroke robot interactions. EMBC 2025, pp. 1–7. doi:10.1109/EMBC58623.2025.11252623
- Li L, Peng W, Chen J, Sun S, Wang J. Phase-specific biomechanical characterization of upper limb movements in stroke. *Bioengineering*. 2025;12:1144. doi:10.3390/bioengineering12111144
- Li L, Wang J, Chen J, Sun S, Peng W. Phase-specific multimodal biomarkers enable explainable assessment of upper limb dysfunction in chronic stroke. *Front Neurosci*. 2025;19:1737407. doi:10.3389/fnins.2025.1737407
- Hoyle A, Jabban L, Rivadulla AR, Nyírő B, O'Neill E, Metcalfe B, Coyle D. Neurocomputational models of stroke: a systematic review and perspectives for rehabilitation. *J NeuroEng Rehabil*. 2026;23:361. doi:10.1186/s12984-026-02116-1
- Durandau G, Farina D, Asín-Prieto G, Dimbwadyo-Terrer I, Lerma-Lara S, Pons JL, Moreno JC, Sartori M. Voluntary control of wearable robotic exoskeletons by patients with paresis via neuromechanical modeling. *J NeuroEng Rehabil*. 2019;16:91. doi:10.1186/s12984-019-0559-z
- Chen Y, Wang W, Diao J, Wang D, Jian Z, Wang Y, Jiang Z. Digital-twin-based patient evaluation during stroke rehabilitation. ICCPS 2023, pp. 22–33. doi:10.1145/3576841.3585923
- Mosconi D, Bó APL, Siqueira AAG. Predictive simulations with OpenSim Moco to investigate the interaction between human and assistive exoskeleton. EMBC 2023, pp. 1–4. doi:10.1109/EMBC40787.2023.10340617
- Rodgers H, Bosomworth H, Krebs HI, van Wijck F, Howel D, Wilson N, Aird L, Alvarado N, et al. Robot assisted training for the upper limb after stroke (RATULS): a multicentre randomised controlled trial. *Lancet*. 2019;394:51–62. doi:10.1016/S0140-6736(19)31055-4
- Mehrholz J, Pohl M, Platz T, Kugler J, Elsner B. Electromechanical and robot-assisted arm training for improving activities of daily living, arm function, and arm muscle strength after stroke. *Cochrane Database Syst Rev*. 2018. doi:10.1002/14651858.CD006876.pub5
- Gower V, Aprile I, Falchini F, Fasano A, Germanotta M, Randazzo M, Spinelli F, Trieste L, et al. Cost analysis of technological vs. conventional upper limb rehabilitation for patients with neurological disorders. *Front Public Health*. 2024. doi:10.3389/fpubh.2024.1445099

Discussion-relevant:
- Avni I, Arac A, Goldhamer N, Binyamin-Netser R, Kramer S, Bar-Haim S, Krakauer JW, Shmuelof L. The changing contributions of weakness and the flexor synergy to post-stroke arm function over time: a kinematic re-examination of Twitchell. bioRxiv 2026. doi:10.64898/2026.02.03.703629
- Suvada KC, Dewald JP, Acosta AM. Quantifying the effect of trunk postural control on reaching with progressive shoulder abduction loading in hemiparetic stroke. bioRxiv 2026. doi:10.64898/2026.09.14.750678
- Faity G, Mottet D, Froger J, Delorme M. Target precision shapes trunk compensation after stroke. medRxiv 2026. doi:10.64898/2026.10.01.26364468
- Chishty HA, Sergi F. A multi-objective simulation-optimization framework for the design of a compliant gravity balancing orthosis. bioRxiv 2024. doi:10.1101/2024.02.16.580745

Peripheral (found and checked; cite only if the text goes there):
- Ou C, Peng Y, Zhang F. Pathology-informed personalized exoskeleton assistance for post-stroke gait rehabilitation via simulation-to-real RL. *Healthcare*. 2026;14:1523. doi:10.3390/healthcare14111523
- Garnault P, Aoustin Y, Arakelian V. Optimization of an exosuit design for elbow and shoulder joints considering comfort and safety (OpenSim, drinking task). ICORR 2025, pp. 30–35. doi:10.1109/ICORR66766.2025.11062959
- Shourijeh MS, Stampas A, Chang SH, Korupolu R, Francisco GE. Advancements in understanding spasticity: a neuromusculoskeletal modeling perspective. *J Clin Med*. 2025;14:8092. doi:10.3390/jcm14228092
- Narayanamurthy R, Jayakumar S, Elango S, Muralidharan V, Chakravarthy VS. A cortico-basal ganglia model for choosing an optimal rehabilitation strategy in hemiparetic stroke. *Sci Rep*. 2019;9:13472. doi:10.1038/s41598-019-49670-4
- Lee KJ, Barradas VR, Liew SL, Schweighofer N. Self-organizing recruitment of compensatory cortical areas post-stroke can maximize residual motor performance. *IEEE TNSRE*. 2026;34:1557–1569. doi:10.1109/TNSRE.2026.3665115
- Kim D, O'Shea LM, Aghamohammadi NR. Insights into the dependence of post-stroke motor recovery on the initial corticospinal tract connectivity from a computational model. *J NeuroEng Rehabil*. 2025;22:8. doi:10.1186/s12984-024-01513-8
- Cotton RJ. KinTwin: imitation learning with torque and muscle driven biomechanical models enables precise replication of able-bodied and impaired movement from markerless motion capture. arXiv 2025. doi:10.48550/arXiv.2505.13436
- Lyu S, Caggiano V, Leonetti M, Farina D, Gionfrida L. Imitation learning for adaptive control of a virtual soft exoglove. arXiv 2025. doi:10.48550/arXiv.2505.09099
- Kanzler CM, Averta G, Schwarz A, Held JPO, Gassert R, Bicchi A, Santello M, Lambercy O, et al. A low-dimensional representation of arm movements and hand grip forces in post-stroke individuals. *Sci Rep*. 2022;12:7601. doi:10.1038/s41598-022-11806-4
- Schwarz A, Bhagubai MMC, Nies SHG, Held JPO, Veltink PH, Buurke JH, Luft AR. Characterization of stroke-related upper limb motor impairments across various upper limb activities by use of kinematic core set measures. *J NeuroEng Rehabil*. 2022;19:2. doi:10.1186/s12984-021-00979-0

Already cited, rechecked: Kopke 2021 (10.1186/s12984-021-00924-1), Sketch 2017 ICORR
(10.1109/ICORR.2017.8009217), Yu 2025 (10.1109/ICORR66766.2025.11063017), Chavarrías
2025 (10.1109/ICORR66766.2025.11063182), Ellis 2016 (10.1186/s12984-016-0203-0). All
resolve, and their content matches how the paper describes them.
