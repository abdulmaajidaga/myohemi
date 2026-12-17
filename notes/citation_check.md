# Citation check, paper v2 (2026-12-17)

Scope: the bib entries with a CHECK note in `paper/v2/references_v2.bib`, plus Ellis, Schut & Dewald
2017. Bibliographic data checked against Crossref (`api.crossref.org/works/<doi>`) and Europe PMC; claims
checked against the abstract, or the open full text where reachable. Nothing in the paper or bib was edited.
Not checked: `sketch2017` (the CHECK there asks whether a peer-reviewed version exists; out of the list given).

## 1. Bibliographic corrections

| key | status | correction |
|---|---|---|
| altmurphy2011 | correct | NNR 25(1):71–80, doi 10.1177/1545968310370748 (online 2010-09, print 2011). No PMC copy. |
| faity2021 | correct | Sci Rep 11:23008, doi 10.1038/s41598-021-02338-4, PMC8626510 (open). |
| mcpherson2022 | **title wrong** | Real title: "Abnormal synergies and associated reactions post-hemiparetic stroke reflect muscle activation patterns of brainstem motor pathways". Front Neurol 13:934670, doi 10.3389/fneur.2022.934670 correct. No paper titled "...and the path to recovery after stroke" was found. |
| iwamuro2008 | correct | APMR 89(11):2121–2128, doi 10.1016/j.apmr.2008.04.022 (Crossref). |
| kodek2003 | **add DOI** | doi 10.3233/THC-2003-11202 (Crossref: Technol Health Care 11(2):89–103, 2003; title as in bib). |
| mcgill1994 | **add DOI** | doi 10.1097/00007632-199403001-00009; Spine 19(6):696–704 (Crossref lists the issue as "Supplement"; published title has typos "Lumber", "Roatation"). |
| zhou2020 | **incomplete** | Zhou C, Wang H, Wang C, Tsai TY, Yu Y, Ostergaard P, Li G, Cha T. "Intervertebral range of motion characteristics of normal cervical spinal segments (C0-T1) during in vivo neck motions." J Biomech 98:109418 (2020). doi 10.1016/j.jbiomech.2019.109418, PMC6938025. |
| cagnie2007 | **incomplete** | Cagnie B, Cools A, De Loose V, Cambier D, Danneels L. "Differences in isometric neck muscle strength between healthy controls and women with chronic neck pain: the use of a reliable measurement." Arch Phys Med Rehabil 88(11):1441–1445 (2007). doi 10.1016/j.apmr.2007.06.776. |
| liu2025neck | **incomplete; year** | Liu M, Quarrington RD, Robertson WSP, Sandoz B, Jones CF. "Passive neck stiffness and range of motion for males and females from early to late adulthood." Spine J 26(3):633–641, **2026** issue (online 2025). doi 10.1016/j.spinee.2025.08.331. decision.md calls it "Liu et al. 2024": make the year consistent. |
| ellis2017 | correct | Title in bib is right. Clin Neurophysiol 128(7):1308–1314, doi 10.1016/j.clinph.2017.04.028, PMC5507628 (author manuscript, open). |

## 2. Claim verdicts

**altmurphy2011**, intro.tex:16 "In functional tasks patients compensate, most visibly with the trunk".
**SUPPORTED (abstract).** 19 chronic stroke, 19 controls, drinking task; "the measures of compensatory
trunk and arm movements discriminated between those with moderate and mild stroke impairment". The abstract
does not say the trunk is the *most visible* compensation; with the four co-cited papers that is fine.
The bib note's "secondary source" can now go; the claim rests on the abstract.
https://doi.org/10.1177/1545968310370748 (abstract via Europe PMC)

**faity2021**, intro.tex:77 "The reserve of joint torque has been proposed as a determinant of movement
coordination". **SUPPORTED (full text open).** Cohort: **26 healthy young adults** (no stroke). "people
recruit their trunk when the torque at the shoulder is too close to the maximum"; trunk share of hand
displacement 11→27% with a hand load; shoulder reserve 25→40% of MVT. Stroke appears only as an
implication. The intro sentence makes no cohort claim, so it is accurate; drop the CHECK. If the text ever
says the reserve was shown *in stroke*, that would be NOT SUPPORTED.
https://pmc.ncbi.nlm.nih.gov/articles/PMC8626510/

**mcpherson2022**, intro.tex:9 "effort to lift and abduct the shoulder brings involuntary flexion of the
elbow, wrist and fingers". **SUPPORTED (full text open), once the title is fixed.** The introduction
defines the flexion synergy as "shoulder abduction coupled with elbow, wrist, and finger flexion"; the
results report that maximal shoulder abduction in the paretic arm produced "secondary torques that were
consistent with expression of the flexion synergy" (elbow, wrist and finger flexion; e.g. secondary
elbow flexion 77.7 ± 4.4% of elbow-flexion MVT). 12 stroke, 6 controls. Fix the bib title.
https://www.frontiersin.org/journals/neurology/articles/10.3389/fneur.2022.934670/full

**iwamuro2008**, intro.tex:21 "Removing part of the arm's weight lowers shoulder and elbow muscle activity in
patients~[prange2009nnr], biceps activity included~[iwamuro2008]". **SUPPORTED (abstract).** N = 10
chronic; "use of the Therapy Assistant WREX led to a reduction in biceps activity across all targets during
the reach (P<.05), in conjunction with a marginally significant reduction in activity of the anterior
deltoid (P<.055). No changes were observed in triceps (P=.47) or brachioradialis activity (P=.28)." The
biceps claim holds. If iwamuro2008 is ever cited for *shoulder* muscle reduction, say "marginal". (WREX
counterbalances the arm with elastic bands; how much of the weight it carries is not in the abstract.)
Abstract via Europe PMC, doi 10.1016/j.apmr.2008.04.022

**kodek2003**: three sentences.
- results.tex:85 "the only published passive elbow moments measured at several shoulder angles":
  **PARTLY.** The abstract confirms passive shoulder and elbow moments in the sagittal plane in 6 healthy
  subjects, with "a large passive moment adjacent angle dependency". "The only" cannot be verified from
  a search; write "one of the few" or "the only ... we found".
- results.tex:85–88, discussion.tex:39 ("within about 30% ... at the sip's shoulder elevation") and
  discussion.tex:68 ("about 1.8 times the measured value above the horizontal"): **UNVERIFIABLE here.**
  The full text is paywalled (IOS Press); the numbers are the project's figure readings
  (`notes/passive_elbow_literature.md`), with the shoulder-angle convention still flagged CHECK. The
  abstract does not give values. Keep the paper's hedges (one subject above the horizontal, figure-read).
  https://content.iospress.com/articles/technology-and-health-care/thc00296

**mcgill1994**, methods.tex:63 "passive trunk stiffness from in-vivo measurements". **SUPPORTED
(abstract), with the caveat already in the text.** Abstract: torsos of 22 men and 15 women bent in a
frictionless jig, in vivo; belts and breath holding stiffen lateral bending and axial rotation but not
flexion/extension. The stiffness values used come from Watt et al. 2022 (PMC9293810, read). Cite both
(McGill as the source, Watt as where the numbers were taken), and add Watt 2022 to the bib.

**zhou2020**, methods.tex:65 "one-hinge neck at the motion-weighted centre of the cervical levels".
**SUPPORTED (abstract; full text is open at PMC, not reached from here because of a captcha).** In vivo dual
fluoroscopy of C0–T1 in asymptomatic subjects, including maximal flexion–extension, reporting per-segment
ROM ("C0-1, similar to C7-T1, was substantially less mobile ... less than 10% of the cervical rotations").
The per-level flexion–extension values used (decision.md §13) are in the full text, not the abstract.
https://doi.org/10.1016/j.jbiomech.2019.109418

**cagnie2007**, methods.tex:66 "strength from \citet{cagnie2007}". **SUPPORTED (abstract).** Biodex
isometric neck flexion/extension in 96 healthy adults aged 20–59; mean peak torque men 24 / 36.4 N m,
women 16.6 / 26.5 N m (flexion / extension). Say in methods which value (sex, age group) was used.
Abstract via Europe PMC, doi 10.1016/j.apmr.2007.06.776

**liu2025neck**, methods.tex:66 "passive stiffness from \citet{liu2025neck}". **SUPPORTED (abstract).**
80 adults aged 20–79, passive head–neck moment–angle in relaxed lying, EMG below a passive threshold,
stiffness per zone for flexion, extension, lateral bending, axial rotation; corridors released (figshare).
Fix authors and year (above).

**ellis2017**, intro.tex:15 "biceps activity at the start of a reach rises with shoulder abduction
load"; discussion.tex:27, 37; intro.tex:104; results.tex:113, 198. **SUPPORTED, one wording fix.** The
value is the "lift" window, "the instantaneous moment 125ms after lifting the arm and acquiring the home
position", i.e. before the reach starts, not "at the start of a reach". Suggest "biceps activity when the
arm is lifted to the start position rises with shoulder abduction load". Abstract: "Abnormal flexion
synergy increased with abduction loading (p<0.001)". Ratios in results.tex:116 (1.29, 2.14) match
0.09/0.07 and 0.15/0.07.
**methods.tex:176–181 needs updating:** "The full text was not available to us" is no longer true (PMC
author manuscript, read 2026-12-17). "Trunk strapped" is **not stated** in the paper; "forearm horizontal"
is an inference (ACT3D "allows motion of the arm in the horizontal plane"; forearm/wrist position not
given). See §3 for the elbow angle.

## 3. Ellis, Schut & Dewald 2017: protocol and EMG (full text, PMC5507628)

Title confirmed: "Flexion Synergy Overshadows Flexor Spasticity During Reaching in Chronic Moderate to
Severe Hemiparetic Stroke". Cohort: 26 chronic (4 F, 22 M), FMA arm 27.19 ± 6.00 /66.

- Posture: "The home position was defined by 90º shoulder abduction, 110º of elbow flexion, and 40º of
  shoulder flexion (horizontal adduction)." Target: "required an additional 90º of elbow extension and 40º
  of shoulder flexion to acquire (10º short of full elbow extension)".
- **Elbow angle resolved:** 110° is a flexion angle (0 = straight). The 180°-included reading
  (elbow_flexion 70) would end at 70° − 90° = −20°, i.e. 20° past straight, so it is impossible. (110 − 90 = 20°, vs "10° short": a 10° inconsistency inside the paper, but only the
  flexion-angle reading fits.) The bench's `elbow = 110` rows are the correct posture; the 70 rows can
  go to a supplement or be dropped.
- Loads: "0%, 13.5%, 25%, 37.5% or 50% of maximum shoulder abduction" in the Methods; 12.5% in the
  Results (typo in one place). 0% = "the limb was made weightless". How the maximum abduction torque was
  measured is not described in this paper.
- Device: ACT3D; trunk restraint not mentioned; no forearm/wrist/hand position or orthosis mentioned.
- EMG: "normalized to the maximum EMG values obtained during the entire protocol" (not an MVC). Values are
  the instantaneous EMG 125 ms after lift, not a change from baseline. Median (IQR):

| load | biceps (lift) | brachioradialis (lift) |
|---|---|---|
| 0% | 0.07 (0.03–0.12) | 0.08 (0.05–0.11) |
| 12.5% | 0.09 (0.04–0.17) | 0.06 (0.05–0.11) |
| 25% | 0.15 (0.07–0.30) | 0.10 (0.05–0.14) |
| 37.5% | 0.16 (0.06–0.35) | 0.10 (0.05–0.18) |
| 50% | 0.19 (0.12–0.40) | 0.10 (0.07–0.19) |

  Also reported: brachioradialis reflex window 0.11/0.11/0.12/0.13/0.11; biceps reflex window only at 0%
  (0.10); the rest in Fig. 4 (not read).

**Traceability:** `ELLIS_BICEPS = (0.07, 0.09, 0.15, 0.16, 0.19)` and `ELLIS_BRD = (0.08, 0.06, 0.10,
0.10, 0.10)` in `analysis/bench_validation_ellis2017.py` (and `ellis2017_fixed_posture.csv`) match the
paper's lift medians exactly. `notes/literature_arm_support.md` §4i was right. To correct:
decision.md §15 and the script docstring ("paper not reachable"; both elbow readings run "neither
preferred"), methods.tex:179–181, related_work.md:24 CHECK. Caveats for the comparison: EMG is normalised
to the protocol maximum, not to MVC; the medians are across patients, not a within-patient curve; the
IQRs are wide (50%: 0.12–0.40), so a model ratio such as 1.55 at 12.5% (elbow 110) vs 1.29 measured
is within the spread of individual patients. Whether "trunk strapped" belongs in the model is the
project's choice, not the paper's.

Sources: https://pmc.ncbi.nlm.nih.gov/articles/PMC5507628/ ; Crossref and Europe PMC REST records per DOI.

## sketch2017

**Publication status:** peer-reviewed as a conference paper; no later journal version found (Europe PMC
author+title search returns only the ICORR paper and the bioRxiv preprint; one web search found nothing else).
Replace the `@misc` with:

```
@inproceedings{sketch2017,
  author    = {Sketch, Sean M. and Simpson, Cole S. and Crevecoeur, Fr{\'e}d{\'e}ric and Okamura, Allison M.},
  title     = {Simulating the impact of sensorimotor deficits on reaching performance},
  booktitle = {2017 International Conference on Rehabilitation Robotics (ICORR)},
  address   = {London, UK},
  year      = {2017},
  pages     = {31--37},
  doi       = {10.1109/ICORR.2017.8009217}
}
```
PMID 28813789. Same title and four authors as the preprint (bioRxiv 10.1101/139857, posted 18 May 2017);
the two abstracts are word-for-word the same.

**What the paper did (read from the preprint full text):** a planar two-DOF arm driven by joint torques
(an "RR torque-controlled robot"; muscle dynamics are only a first-order low-pass filter on the torques),
controlled by near-optimal feedback: MPC with a 30 ms horizon plus an unscented Kalman filter. Three
deficits were each applied on their own, never in combination: (1) abnormal joint coupling, where the
off-diagonal terms of the coupling matrix come from Dewald et al. maximum-effort data and the coupling is
unknown to the internal model; (2) internal-model noise; (3) weakness, the torque limit cut to 80/40/10%.
Coupling caused curved trajectories, longer reaches and overshoot. Weakness had no effect, and noise had
almost none unless raised by about 100x. The comparison with patients is qualitative only ("qualitatively
similar to reaches seen in experiments with hemiparetic patients"). The authors limit the weakness finding
themselves: "no motor impairment due to muscle weakness in a planar, gravity-supported reaching task ...
muscular strength is likely to play a much larger role ... in the presence of gravity or external loads".

**Verdicts**
- intro.tex:48 ("planar two-joint arm under optimal feedback control ... coupling disturbed reaching more
  than weakness or noise ... not musculoskeletal ... compared with patients only qualitatively"):
  **SUPPORTED.** All points match the full text. To be exact, the coupling was coupling *unknown to the
  internal model*, and the controller was near-optimal (MPC + UKF).
- discussion.tex:23 ("compatible with the view that coupling, not weakness alone, shapes paretic arm
  use"): **PARTLY.** The paper does find coupling > weakness, but only in a gravity-supported planar
  reach, and its authors expect weakness to matter more against gravity, which is the condition of our
  drinking task. It never combined deficits, so it says nothing about our weakness x coupling interaction.
  Suggested wording: "...compatible with simulations in which unmodelled joint coupling, not weakness,
  degraded gravity-supported planar reaching~\citep{sketch2017}".
- discussion.tex:104 ("studied one deficit, or a coupling between two, in isometric or planar
  settings~\citep{kopke2021,sketch2017}"): **SUPPORTED** for sketch2017: one deficit at a time, planar.

Sources: https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=DOI:10.1109/icorr.2017.8009217&format=json&resultType=core ;
https://api.crossref.org/works/10.1109/ICORR.2017.8009217 ; https://www.biorxiv.org/content/10.1101/139857.full.pdf ;
https://pubmed.ncbi.nlm.nih.gov/28813789/
