"""
Diagnostic (no model change): MyoArm's elbow-muscle flexion moment arms against cadaver data, and
whether the triceps moment arm explains the healthy extension/flexion torque ratio of 0.41
(check_elbow_strength: 82.8 / 33.6 Nm at Dewald & Beer 2001's posture; healthy adults 0.71-0.90).

Model: upstream MyoArm (seated_model, reference subject, scale 1), forearm neutral (pro_sup 0),
shoulder at 0 elevation, elbow 0-140 deg; TRIlong also at 90 deg abduction (elv_angle 0,
shoulder_elv 90). Moment arm r = -dL/dq (+ = flexion) two ways: MuJoCo's actuator_moment, and
tendon excursion (central difference of actuator_length over +-0.5 deg); they must agree.
Per muscle at elbow 90: peak isometric force F0 x r and the active force at activation 1 (force-
length at the posture, as strength.capacity_matrix) x r, at Dewald's posture (abduction 80, elbow 90).

Literature (values typed from text/tables; FIG = read off a figure, +-0.15 cm):
* Murray, Buchanan & Delp 2000, J Biomech 33:943, doi:10.1016/S0021-9290(00)00051-8, full text,
  Table 2 (10 specimens, tendon displacement, forearm 0 deg pronation-supination): peak / average
  moment arm (cm; average over elbow 20-120 for flexors, 30-120 for triceps) BRD 7.7/5.4, BIC 4.7/3.7,
  ECRL 3.2/2.1, BRA 2.6/2.1, PT 1.7/1.2, TRI 2.3/2.0; PCSA (cm2) BRD 1.2, BIClong 2.5, BICshort 2.1,
  ECRL 1.5, BRA 5.4, PT 2.8, TRIlong 4.3, TRIlat (lateral + medial masses) 10.5; pennation (deg) ECRL 1,
  PT 13, TRIlong 10, TRIlat 8. Their moment-generating potential = PCSA x average moment arm x
  cos(pennation) (computed here from the table; the per-muscle values are only in their Fig. 6).
* Holzbaur, Murray & Delp 2005, Ann Biomed Eng 33:829, doi:10.1007/s10439-005-3320-7 (MoBL-ARMS),
  full text: Table 1 peak forces (N) TRIlong 798.5, TRIlat 624.3, TRImed 624.3, ANC 350.0, BIClong
  624.3, BICshort 435.6, BRA 987.3, BRD 261.3, PT 566.2, ECRL 304.9; "mabave" (average moment arm, cm,
  joint not stated) TRI -2.1, ANC -1.2, BIC 3.6, BRA 1.8, BRD 5.7. Fig. 3A (FIG) elbow 90, forearm
  neutral, flexion moment arm (cm): model / Murray 1995 male / Murray 1995 female / Murray 2002
  (the model's specimen) TRI -2.0/-1.8/-1.8/-1.9, BRA 2.2/2.9/2.4/2.4, BIC 4.6/3.7/3.9/5.4,
  BRD 7.8/5.2/4.6/8.2, PT 1.4/2.1/1.1/1.9. Text: model peak isometric elbow flexion 103 Nm vs ~77 Nm
  in the literature, extension ~43 vs 52 Nm.
* Murray, Delp & Buchanan 1995, J Biomech 28:513, doi:10.1016/0021-9290(94)00114-J: abstract only
  (no values); its two specimens enter through Holzbaur 2005 Fig. 3A.
* Ettema, Styles & Kippers 1998, Hum Mov Sci 17:201, full text, Table 2: F-E moment arms (mm) of
  3 specimens at elbow angle 95 deg, forearm 0 (mid-prone). Their elbow angle increases towards
  extension (Fig. 2 caption), i.e. the included angle: 95 = 85 deg flexion (convention inferred, CHECK).
  Multi-segment muscles averaged over segments.
* Columns "extension_Nm"/"flexion_Nm" of the summary rows hold the unit named in their source label.
  murray2000_pcsa_x140_N = Murray 2000 PCSA x 140 N/cm2 (Holzbaur's specific tension for elbow muscles);
  TRIlat + TRImed combined: 10.5 cm2 (in the force_ratio rows).
* Amis 1979 and Pigeon 1996: full texts not accessible; not used.

    OMP_NUM_THREADS=1 python -m myohemi.analysis.check_elbow_moment_arms
    # -> output/diagnostics/elbow_moment_arms.csv
"""
from __future__ import annotations

import os

import mujoco
import numpy as np
import pandas as pd

from myohemi.analysis.check_elbow_strength import elbow_capacity
from myohemi.analysis.check_passive_triceps import OUT, Probe
from myohemi.impairment.strength import _muscles
from myohemi.models.seated import seated_model

MUSCLES = ("TRIlong", "TRIlat", "TRImed", "ANC", "BIClong", "BICshort", "BRA", "BRD", "PT", "ECRL")
EXT = ("TRIlong", "TRIlat", "TRImed", "ANC")
ELBOWS = np.arange(0, 141, 10)
DEWALD = dict(elv_angle=0, shoulder_elv=80, elbow_flexion=90)
DEWALD_MODEL = (82.78, 33.62)      # check_elbow_strength, MyoArm healthy at Dewald's posture (flex, ext Nm)

# Murray 2000 Table 2: (peak cm, average cm, PCSA cm2, pennation deg); TRI moment arm is shared
MURRAY2000 = {"BRD": (7.7, 5.4, 1.2, 0), "BIClong": (4.7, 3.7, 2.5, 0), "BICshort": (4.7, 3.7, 2.1, 0),
              "ECRL": (3.2, 2.1, 1.5, 1), "BRA": (2.6, 2.1, 5.4, 0), "PT": (1.7, 1.2, 2.8, 13),
              "TRIlong": (-2.3, -2.0, 4.3, 10), "TRIlat+med": (-2.3, -2.0, 10.5, 8)}
HOLZBAUR_F0 = {"TRIlong": 798.5, "TRIlat": 624.3, "TRImed": 624.3, "ANC": 350.0, "BIClong": 624.3,
               "BICshort": 435.6, "BRA": 987.3, "BRD": 261.3, "PT": 566.2, "ECRL": 304.9}
HOLZBAUR_MABAVE = {"TRIlong": -2.1, "TRIlat": -2.1, "TRImed": -2.1, "ANC": -1.2, "BIClong": 3.6,
                   "BICshort": 3.6, "BRA": 1.8, "BRD": 5.7}
# Holzbaur 2005 Fig. 3A (FIG +-0.15 cm), elbow 90, forearm neutral
FIG3A = {"model MoBL-ARMS": {"TRI": -2.0, "BRA": 2.2, "BIC": 4.6, "BRD": 7.8, "PT": 1.4},
         "Murray1995 male": {"TRI": -1.8, "BRA": 2.9, "BIC": 3.7, "BRD": 5.2, "PT": 2.1},
         "Murray1995 female": {"TRI": -1.8, "BRA": 2.4, "BIC": 3.9, "BRD": 4.6, "PT": 1.1},
         "Murray2002 specimen": {"TRI": -1.9, "BRA": 2.4, "BIC": 5.4, "BRD": 8.2, "PT": 1.9}}
# Ettema 1998 Table 2, elbow angle 95 (= flexion 85), specimens #1-#3, mm (segments listed)
ETTEMA = {"TRIlong": [[-17.5], [-27.2], [-28.9]],
          "TRImed": [[-19.2, -19.3], [-23.7, -23.3], [-29.9, -30.1]],
          "TRIlat": [[-20.8, -22.6], [-27.8, -25.0], [-27.8, -30.1]],
          "BIClong": [[44.6], [61.7], [52.2]], "BICshort": [[46.2], [59.2], [49.2]],
          "BRA": [[17.2, 29.5, 38.5], [24.4, 39.6, 57.7], [22.8, 32.4, 37.8]],
          "BRD": [[49.7, 76.3], [75.4, 91.0], [58.8, 115.7]],
          "PT": [[25.0], [17.3], [21.3]], "ECRL": [[20.4], [35.7], [31.4]]}
FIG_KEY = {"TRIlong": "TRI", "TRIlat": "TRI", "TRImed": "TRI", "BIClong": "BIC", "BICshort": "BIC",
           "BRA": "BRA", "BRD": "BRD", "PT": "PT"}


def moment_arms(pr, idx, **pose):
    """(r_actuator_moment, r_excursion) in mm, + = flexion, at elbow angles ELBOWS."""
    ra, rx = [], []
    h = 0.5
    for e in ELBOWS:
        r = pr.evaluate(pr.x(elbow_flexion=float(e), **pose))
        ra.append(-1e3 * r["R_elbow"][idx])
        lp = pr.evaluate(pr.x(elbow_flexion=float(e) + h, **pose))["length"][idx]
        lm = pr.evaluate(pr.x(elbow_flexion=float(e) - h, **pose))["length"][idx]
        rx.append(-1e3 * (lp - lm) / np.radians(2 * h))
    return np.array(ra), np.array(rx)


def main():
    m = seated_model(1.0, 1.0)
    pr = Probe(m)
    idx = [pr.names.index(n) for n in MUSCLES]
    F0 = m.actuator_gainprm[idx, 2]
    ra, rx = moment_arms(pr, idx)
    ra_abd, rx_abd = moment_arms(pr, idx, elv_angle=0.0, shoulder_elv=90.0)
    rows = []
    for k, e in enumerate(ELBOWS):
        for j, n in enumerate(MUSCLES):
            rows.append(dict(kind="model_curve", muscle=n, elbow_flexion=int(e), shoulder="elv0",
                             source="MyoArm actuator_moment", moment_arm_mm=ra[k, j], excursion_mm=rx[k, j]))
            if n == "TRIlong":
                rows.append(dict(kind="model_curve", muscle=n, elbow_flexion=int(e), shoulder="abd90",
                                 source="MyoArm actuator_moment", moment_arm_mm=ra_abd[k, j],
                                 excursion_mm=rx_abd[k, j]))
    agree = max(np.abs(ra - rx).max(), np.abs(ra_abd - rx_abd).max())

    # model peak / average over Murray 2000's ranges (1-deg grid)
    fine = np.arange(20, 121, 1.0)
    r_fine = np.array([-1e3 * pr.evaluate(pr.x(elbow_flexion=float(e)))["R_elbow"][idx] for e in fine])
    ok = {n: (fine >= (30 if n in EXT else 20)) for n in MUSCLES}
    peak = {n: r_fine[ok[n], j][np.argmax(np.abs(r_fine[ok[n], j]))] for j, n in enumerate(MUSCLES)}
    avg = {n: r_fine[ok[n], j].mean() for j, n in enumerate(MUSCLES)}

    i90 = list(ELBOWS).index(90)
    cap = elbow_capacity(m, DEWALD)
    mus = list(_muscles(m))
    Fact = {n: abs(cap[mus.index(pr.names.index(n))]) / max(abs(ra[i90, j]) * 1e-3, 1e-9)
            for j, n in enumerate(MUSCLES)}
    for j, n in enumerate(MUSCLES):
        mur = MURRAY2000.get(n, MURRAY2000["TRIlat+med"] if n in ("TRIlat", "TRImed") else None)
        et = ETTEMA.get(n)
        et_spec = [float(np.mean(s)) for s in et] if et else None
        rows.append(dict(
            kind="at_elbow90", muscle=n, elbow_flexion=90, shoulder="elv0",
            source="comparison", moment_arm_mm=ra[i90, j], excursion_mm=rx[i90, j],
            model_peak_mm=peak[n], model_avg_mm=avg[n],
            murray2000_peak_mm=10 * mur[0] if mur else np.nan, murray2000_avg_mm=10 * mur[1] if mur else np.nan,
            holzbaur_mabave_mm=10 * HOLZBAUR_MABAVE.get(n, np.nan),
            **{f"fig3a_{k.split()[0]}_{k.split()[1]}_mm": 10 * v.get(FIG_KEY.get(n, ""), np.nan)
               for k, v in FIG3A.items()},
            ettema85_mean_mm=np.mean(et_spec) if et else np.nan,
            ettema85_min_mm=min(et_spec) if et else np.nan, ettema85_max_mm=max(et_spec) if et else np.nan,
            F0_N=F0[j], holzbaur_F0_N=HOLZBAUR_F0.get(n, np.nan),
            murray2000_pcsa_x140_N=140 * MURRAY2000[n][2] if n in MURRAY2000 else np.nan,
            F0_x_r_Nm=F0[j] * ra[i90, j] * 1e-3,
            dewald_active_x_r_Nm=float(cap[mus.index(pr.names.index(n))]), dewald_active_force_N=Fact[n],
            holzbaur_F0_x_fig3a_r_Nm=HOLZBAUR_F0.get(n, np.nan) * 1e-2 * FIG3A["model MoBL-ARMS"].get(
                FIG_KEY.get(n, ""), np.nan)))
    T = pd.DataFrame(rows)

    # ------------------------------------------------ summary: what the triceps moment arm explains
    flex, ext = DEWALD_MODEL
    tri = -sum(float(cap[mus.index(pr.names.index(n))]) for n in ("TRIlong", "TRIlat", "TRImed"))
    r90 = -ra[i90, 0]
    lit = {"Murray1995 specimens FIG": 18.0, "MoBL-ARMS FIG": 20.0, "Murray2000 average": 20.0,
           "Murray2000 peak": 23.0,
           "Ettema1998 TRIlong mean, flexion 85": float(-np.mean([np.mean(s) for s in ETTEMA["TRIlong"]]))}
    summ = []
    for k, L in lit.items():
        e2 = ext + tri * (L / r90 - 1)
        summ.append(dict(kind="ratio_counterfactual", source=k, moment_arm_mm=L, extension_Nm=e2,
                         flexion_Nm=flex, ratio=e2 / flex))
    need = r90 * (1 + (0.74 * flex - ext) / tri)
    summ.append(dict(kind="ratio_counterfactual", source="triceps r needed for ratio 0.74", moment_arm_mm=need,
                     extension_Nm=0.74 * flex, flexion_Nm=flex, ratio=0.74))
    # PCSA-weighted capacity (Murray 2000's definition) vs the model with the same moment-arm averages
    mur_cap = {n: v[2] * v[1] * np.cos(np.radians(v[3])) for n, v in MURRAY2000.items()}
    mur_fl = sum(v for n, v in mur_cap.items() if v > 0)
    mur_ex = -sum(v for n, v in mur_cap.items() if v < 0)
    mod_cap = {n: F0[j] * avg[n] * 1e-3 for j, n in enumerate(MUSCLES) if n != "ANC"}   # Nm
    mod_fl = sum(v for v in mod_cap.values() if v > 0)
    mod_ex = -sum(v for v in mod_cap.values() if v < 0)
    pcsa_ex = MURRAY2000["TRIlong"][2] + MURRAY2000["TRIlat+med"][2]
    pcsa_fl = sum(MURRAY2000[n][2] for n in ("BRD", "BIClong", "BICshort", "ECRL", "BRA", "PT"))
    f_ex = sum(F0[MUSCLES.index(n)] for n in ("TRIlong", "TRIlat", "TRImed"))
    f_fl = sum(F0[MUSCLES.index(n)] for n in ("BRD", "BIClong", "BICshort", "ECRL", "BRA", "PT"))
    h_ex = sum(HOLZBAUR_F0[n] for n in ("TRIlong", "TRIlat", "TRImed"))
    h_fl = sum(HOLZBAUR_F0[n] for n in ("BRD", "BIClong", "BICshort", "ECRL", "BRA", "PT"))
    summ += [dict(kind="capacity_ratio", source="Murray2000 PCSA x avg r x cos(pennation), Table 2 (cm3)",
                  extension_Nm=mur_ex, flexion_Nm=mur_fl, ratio=mur_ex / mur_fl),
             dict(kind="capacity_ratio", source="MyoArm F0 x avg r (same ranges), same muscles (Nm)",
                  extension_Nm=mod_ex, flexion_Nm=mod_fl, ratio=mod_ex / mod_fl),
             dict(kind="force_ratio", source="Murray2000 PCSA triceps / (BRD+BIC+ECRL+BRA+PT) (cm2)",
                  extension_Nm=pcsa_ex, flexion_Nm=pcsa_fl, ratio=pcsa_ex / pcsa_fl),
             dict(kind="force_ratio", source="MyoArm F0 triceps / (BRD+BIC+ECRL+BRA+PT) (N)",
                  extension_Nm=f_ex, flexion_Nm=f_fl, ratio=f_ex / f_fl),
             dict(kind="force_ratio", source="Holzbaur2005 F0 triceps / (BRD+BIC+ECRL+BRA+PT) (N)",
                  extension_Nm=h_ex, flexion_Nm=h_fl, ratio=h_ex / h_fl),
             dict(kind="peak_moment", source="Holzbaur2005 text, MoBL-ARMS model", extension_Nm=43,
                  flexion_Nm=103, ratio=43 / 103),
             dict(kind="peak_moment", source="Holzbaur2005 text, literature (Amis, Buchanan)", extension_Nm=52,
                  flexion_Nm=77, ratio=52 / 77)]
    # both corrections: triceps r to 20 mm and extensor/flexor force share to Murray's PCSA share
    e_both = ext + tri * (20.0 / r90 * (pcsa_ex / pcsa_fl) / (f_ex / f_fl) - 1)
    summ.append(dict(kind="ratio_counterfactual", source="triceps r 20 mm and triceps force x (PCSA share / F0 share)",
                     moment_arm_mm=20.0, extension_Nm=e_both, flexion_Nm=flex, ratio=e_both / flex))
    T = pd.concat([T, pd.DataFrame(summ)], ignore_index=True)
    os.makedirs(OUT, exist_ok=True)
    T.to_csv(os.path.join(OUT, "elbow_moment_arms.csv"), index=False)

    pd.set_option("display.width", 220)
    print(f"actuator_moment vs tendon excursion: max |difference| {agree:.4f} mm")
    print("\nModel moment arm (mm, + flexion), shoulder elv 0, forearm neutral:")
    print(pd.DataFrame(ra, index=ELBOWS, columns=MUSCLES).round(1).to_string())
    print("\nTRIlong at 90 abduction:", np.round(ra_abd[:, 0], 1))
    A = T[T.kind == "at_elbow90"].set_index("muscle")
    cols = ["moment_arm_mm", "model_peak_mm", "model_avg_mm", "murray2000_peak_mm", "murray2000_avg_mm",
            "fig3a_model_MoBL-ARMS_mm", "fig3a_Murray1995_male_mm", "fig3a_Murray1995_female_mm",
            "fig3a_Murray2002_specimen_mm", "ettema85_mean_mm", "ettema85_min_mm", "ettema85_max_mm",
            "holzbaur_mabave_mm"]
    print("\nAt elbow 90 (Ettema at 85):")
    print(A[cols].round(1).to_string())
    print(A[["F0_N", "holzbaur_F0_N", "murray2000_pcsa_x140_N", "F0_x_r_Nm", "dewald_active_force_N", "dewald_active_x_r_Nm"]].round(1).to_string())
    print()
    print(pd.DataFrame(summ)[["kind", "source", "moment_arm_mm", "extension_Nm", "flexion_Nm", "ratio"]]
          .round(3).to_string())


if __name__ == "__main__":
    main()
