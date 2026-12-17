# Related work: notes for the v2 Introduction (draft 2026-12-17)

Every work cited in `intro.tex` is listed with its key, one line on what it did and
one on how it relates to us. **[HEAVY]** marks works the Introduction relies on
heavily. "Read" levels come from `notes/literature_review.md` and
`notes/literature_arm_support.md`. All bibliographic details in
`references_v2.bib` were checked against Crossref on 2026-12-17.
FMA values are out of 66 unless stated. None of these cohorts can be ranked against
the MHH patients (partial FMA 16–20 **out of 20**).

## 1. The impaired arm: deficits and how they depend on load

| Key | What it did | Relation to us |
|---|---|---|
| `dewald2001` **[HEAVY]** | Dewald & Beer 2001, *Muscle Nerve* 24:273. Isometric joint torques, 8 chronic patients (FMA 17–56): paretic/non-paretic strength per action (Table 2); secondary elbow flexion during maximal abduction (Fig. 4). Full text. | Source of the weakness profile and the synergy gain (0.85 → 0.891). The anchor cohort is more impaired than MHH. |
| `mccrea2003` | McCrea, Eng & Hodgson 2003, *Muscle Nerve* 28:46. Peak isometric torque per action in 20 stroke (FMA 38 ± 19) and 10 controls. Full text, Fig. 3 digitised. | Supports "weakness differs between actions"; earlier weakness profile, superseded by Dewald. Disagrees with Dewald on the pattern. |
| `ellis2007` | Ellis, Acosta, Yao & Dewald 2007, *Exp Brain Res* 176:594. Position-dependent torque coupling and EMG, 11 chronic (FMA 18–49). Full text. | Synergy evidence; dual-task check that the linear synergy fails (§14). |
| `miller2012` | Miller & Dewald 2012, *Clin Neurophysiol* 123:1216. Involuntary wrist/finger flexion rises with abduction load (FMA 10–37). | Check of the synergy's wrist/finger part. Read level not recorded in notes: confirm. |
| `mcpherson2022` | McPherson & Dewald 2022, *Front Neurol*: review of abnormal synergies after stroke. | General citation for flexion synergy. Reused from the old bib; content not summarised in the notes. |
| `chae2002` | Chae et al. 2002, *NNR* 16:241. Wrist antagonist/agonist ratios 0.55–0.63 paretic vs ~0.2 non-paretic, 26 patients (FMA 43 ± 17). Full text (tables). | Supports co-contraction as a deficit. Wrist only, no elbow data. |
| `sukal2007` | Sukal, Ellis & Dewald 2007, *Exp Brain Res* 183:215. ACT3D: work area falls as active abduction support rises, 18 stroke. Abstract only. | Load dependence of the synergy; motivation for arm support. |
| `ellis2008` | Ellis, Sukal, DeMott & Dewald 2008, *NNR* 22:321. Work area under 9 loads (0–2× arm weight), 11 chronic, correlates with clinical scores. Abstract only. | Same as above. |
| `ellis2016` | Ellis, Lan, Yao & Dewald 2016, *JNER* 13:95. Review of abduction-loading paradigms. Full text. | Methods reference: loads as % of max abduction torque. |
| `ellis2017` **[HEAVY]** | Ellis, Schut & Dewald 2017, *Clin Neurophysiol* 128:1308. Biceps EMG at lift rises with abduction load 0–50% (26 chronic, FMA 27 ± 6). **CHECK provenance:** decision.md §15 (2026-12-16) says the full text was not reachable when the validation was built (protocol and medians from project notes); read the paper and verify the elbow angle and the medians before submission. | Validation target 1 of the bench (§15): graded rise reproduced only where the model holds the posture (≤12.5–25% load), steeper than measured; saturating synergy contradicted. |

## 2. Compensation in functional tasks

| Key | What it did | Relation to us |
|---|---|---|
| `cirstea2000` | Cirstea & Levin 2000, *Brain*: compensatory trunk and arm strategies in stroke reaching. | Trunk compensation as a known feature. Reused from old bib. |
| `michaelsen2001` | Michaelsen et al. 2001, *Stroke*: trunk restraint during reaching recovery. | Same. Reused from old bib. |
| `altmurphy2011` | Alt Murphy, Willén & Sunnerhagen 2011, *NNR* 25:71: kinematics of reaching and drinking from a glass after stroke. | Drinking-task kinematics incl. trunk displacement. **Content not verified by us (unverified in the notes).** |
| `jayasinghe2021` | Jayasinghe et al. 2021, *J Appl Biomech*: compensatory trunk movement in naturalistic tasks in chronic stroke. | Same. Reused from old bib. |

## 3. Arm support and exoskeleton controllers in patients

| Key | What it did | Relation to us |
|---|---|---|
| `prange2009nnr` **[HEAVY]** | Prange et al. 2009, *NNR* 23:478. Freebal gravity compensation, 8 stroke (FM median 43.5): EMG −25 to −50% in 5 of 6 muscles; triceps unchanged in reach; excursions unchanged. Full text. | Validation target 2 (§15): direction reproduced, magnitude overstated (model −90 to −100%). |
| `prange2009jek` | Prange et al. 2009, *J Electromyogr Kinesiol* 19:e40. Healthy elderly (n = 10): lower EMG, same pattern under gravity compensation. Abstract only. | Used for "healthy results do not transfer directly". |
| `prange2010` | Prange et al. 2010, *JNER* 7:14. Full support vs resisted elevation, 13 chronic + 5 healthy: end-reach angles 7–14° smaller with resistance. Full text. | Posture effect of load; not support vs none. |
| `iwamuro2008` | Iwamuro et al. 2008, *Arch PMR* 89:2121. WREX passive orthosis, 10 chronic: reach distance up, biceps down. Abstract only. | Direction of EMG change under support. |
| `kopke2025` | Kopke, Ellis & Hargrove 2025, *IEEE TNSRE* 33:1108. Myoelectric control of an arm-support robot, n = 5. Full text. | Example of a controller evaluated in a small patient cohort. |
| `arnold2025` | Arnold et al. 2025, *Nat Commun* 16:7091. ML-controlled soft shoulder robot, 5 stroke + 4 ALS. Full text. | Same; trunk displacement −12.6% in stroke (drinking pooled). |
| `esser2025` | Esser et al. 2025, *Wearable Technol* 6:e42. Myoshirt exosuit at 30–40% gravity support, 9 mixed (3 stroke). Full text. | Same; drinking task elbow extension +13.5%. |

## 4. Musculoskeletal simulation and stroke models

| Key | What it did | Relation to us |
|---|---|---|
| `kopke2021` **[HEAVY]** | Kopke, Hargrove & Ellis 2021, *JNER* 18:134. 12 chronic (FMA 26.9 ± 8.4) + 12 controls, isometric dual task, plus OpenSim shoulder model with uniform weakness (25–75%) and an activation floor (10–20%). Full text. | Closest arm precedent: weakness alone insufficient, co-activation reproduced the drop. Isometric, uniform deficits. |
| `sketch2017` **[HEAVY]** | Sketch et al. 2017, bioRxiv 139857. Planar 2-DOF arm, optimal feedback control, coupling / noise / weakness. Intro read. | Coupling matters more than weakness; not musculoskeletal; qualitative comparison. |
| `faity2024` **[HEAVY]** | Faity et al. 2024, *J Neurophysiol* 132:470. Force-reserve cost predicts trunk compensation under induced shoulder weakness, 20 healthy. Full text (Eqs. 1–8). | The cost of our posture solver. |
| `faity2021` | Faity et al. 2021, *Sci Rep* 11:23008. Reserve of joint torque and movement coordination. Abstract level. | Background for the force-reserve idea. **Confirm cohort/claim.** |
| `alborno2020` | Al Borno, Hicks & Delp 2020, *J R Soc Interface* 17:20200011. Predictive OpenSim reaching, motor modularity. Abstract. | Predictive reaching in healthy arms. |
| `green2022` | Green et al. 2022, *Multibody Syst Dyn* 56:313. Closed-chain OpenSim arm + robot. Abstract. | Arm–robot interaction in simulation, no impairment. |
| `yu2025` | Yu et al. 2025, ICORR (arXiv 2412.04700). SpasticMyoElbow: stretch-reflex elbow + robot, synthetic data. Preprint read (Eq. 1, Table I). | Single-joint spasticity for pHRI; no patients. |
| `chavarrias2025` | Chavarrías et al. 2025, ICORR. RL exoskeleton torque control under differentiable spasticity, knee. Abstract. | "Test an exoskeleton on an impaired model" framing; lower limb. |
| `delp2007` | Delp et al. 2007, *IEEE TBME*: OpenSim. | Platform. |
| `todorov2012` | Todorov et al. 2012, IROS: MuJoCo. | Physics engine. |
| `caggiano2022` | Caggiano et al. 2022, L4DC/PMLR: MyoSuite. | Platform we build on. |
| `wang2022` | Wang et al. 2022, ICRA: MyoSim MuJoCo musculoskeletal models. | Origin of MyoSuite's models. Read level not recorded: confirm content. |

## 5. Data

| Key | What it did | Relation to us |
|---|---|---|
| `averta2021ulimb` **[HEAVY]** | Averta et al. 2021, *GigaScience* 10:giab043. U-Limb database; MHH group: drinking task, kinematics + separate EMG. Full text. | Validation data. Partial FMA out of 20. |

## Candidate additions [CHECK] (not cited in intro.tex)

| Work | Why it may be needed | What to check |
|---|---|---|
| Source for cost and duration of exoskeleton / robot trials in stroke (systematic review of upper-limb robot RCTs, e.g. a Cochrane review of electromechanical arm training) | Supports the intro's "[CHECK]" on costly, slow patient studies | Find and read; none is in the notes |
| Saul et al. 2015 / Holzbaur et al. 2005 upper-extremity models | Standard OpenSim arm models; MyoArm descends from this lineage | Not in the notes; confirm MyoArm's provenance in myo_sim docs |
| Seth et al. 2018 (OpenSim 4) | Current OpenSim reference | Not in the notes |
| Jones et al. 2026 (BioRob), Lyu et al. 2025 (ICORR) | MyoSuite-family impairment models (leg weakness; hand exoglove) — closest MyoSuite precedents | Listed as unverified in literature_review §1b: existence and content |
| Li et al. 2025, *Front Neurosci* 19:1737407 | Trunk compensation as dominant predictor; CCI method | Checked in notes but no full bib details; get DOI |
| Faity et al. 2026, *NNR* | Lightening the arm reduces trunk compensation in stroke (−13%) — directly relevant to arm support | Notes say verified but give no volume/DOI |
| Beer, Given & Dewald 1999, *Arch PMR* 80:766 | Task-dependent weakness (synergy within strength testing) | Crossref confirms; notes abstract-level only. Add if the Methods discuss weakness form |
| Ellis, Sukal-Moulton & Dewald 2009, *NNR* 23:862 | Progressive abduction loading training | Full text read; relevant only if the Discussion mentions training |
| Sukal-Moulton / Huang 2024 "severe" band, Choi 2023 | **Do not use** for severity framing: the MHH score is out of 20 | — |
| Coprocessor Actor Critic 2024 (arXiv 2406.06714) | MyoSuite reaching with a stroke brain model | Authors unknown in notes; verify |
| Kloosterman et al. 2010 | Gravity compensation in cervical SCI | Not stroke; cite only as contrast |

## Novelty wording

The intro hedges ("To our knowledge, no openly available musculoskeletal arm
combines …") and flags [CHECK], because the 2024–2026 search (literature_review
§1b) was run by an external tool and its additions are unverified. "First" is not
used. Kopke 2021 is the comparison the wording must not overreach against: it did
model weakness and co-activation in an arm, isometrically.
