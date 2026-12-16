"""Ellis dual task with cohort-consistent elbow strength (diagnostic).
The core stroke model has Dewald & Beer 2001's weakness: paretic elbow extension / flexion MVT ~0.29;
Ellis et al. 2007's patients: 20.5 / 32.6 Nm = 0.63 at position 4 (positions 1-3: 14.6-23.9 / 27.6-36.3).
Scale the elbow extensors' torque contribution (muscles with an elbow-extension moment at the posture)
so the model's extension/flexion MVT ratio equals R (0.50 / 0.63 / 0.75), then fit the synergy forms:
linear (Dewald gain 0.891), saturating with the Dewald anchor (g f(1) = 0.891), and free (g, e_s).
    OMP_NUM_THREADS=1 python -m myohemi.analysis.synergy_ellis_cohort"""
import os
import numpy as np, pandas as pd
from myohemi.analysis import synergy_saturation_ellis as E
from myohemi.controller import calibrate as C
from myohemi.controller.drinking import WEAKNESS_PROFILE
from myohemi.impairment.strength import apply_strength, fit_strength
from myohemi.models.seated import seated_model

m = seated_model()
apply_strength(m, fit_strength(m, profile=WEAKNESS_PROFILE)[0])
base = {pos: E.problem(m, pose) for pos, pose in C.ELLIS_POSITIONS.items()}
meas = {(p, l): C.ELLIS_DUAL[("stroke", p, "extension")][i] for p in base for i, l in ((0, 0.25), (2, 0.75))}

def scaled(R):
    Ps = {}
    for pos, P in base.items():
        P = dict(P)
        ext = P["elb"] < 0                              # muscles with an elbow-extension moment
        flex = E.lp_max(P, P["elb"], 0.0, None, linear=True)
        extm = E.lp_max(P, -P["elb"], 0.0, None, linear=True)
        f = R * flex / extm
        P["elb"] = np.where(ext, P["elb"] * f, P["elb"])
        P["abd"] = np.where(ext, P["abd"] * f, P["abd"])    # same muscles stronger: all their moments scale
        Ps[pos] = P
    return Ps

def res(Ps, g, e_s, linear=False):
    T = E.dual_task(Ps, g, e_s, linear=linear, levels=(0.25, 0.75))
    return np.array([T.query("position == @p and level == @l").extension.iloc[0] - v for (p, l), v in meas.items()])

rows = []
for R in (0.29, 0.50, 0.63, 0.75):
    Ps = base if R == 0.29 else scaled(R)
    r = res(Ps, 0.891, None, linear=True)
    rows.append(dict(R=R, form="linear Dewald", gain=0.891, e_s=np.nan, sse=r @ r, **{f"res_{p}_{int(100*l)}": v for (p, l), v in zip(meas, r)}))
    best = None
    for e_s in np.r_[0.05:1.05:0.05]:
        r = res(Ps, 0.891 / min(1 / e_s, 1.0), e_s)
        if best is None or r @ r < best[0]:
            best = (r @ r, e_s, r)
    rows.append(dict(R=R, form="saturating, Dewald anchor", gain=0.891, e_s=best[1], sse=best[0], **{f"res_{p}_{int(100*l)}": v for (p, l), v in zip(meas, best[2])}))
    best = None
    for g in np.r_[0.1:1.25:0.1]:
        for e_s in np.r_[0.05:1.05:0.05]:
            r = res(Ps, g, e_s)
            if best is None or r @ r < best[0]:
                best = (r @ r, g, e_s, r)
    rows.append(dict(R=R, form="free (g, e_s)", gain=best[1], e_s=best[2], sse=best[0], **{f"res_{p}_{int(100*l)}": v for (p, l), v in zip(meas, best[3])}))
T = pd.DataFrame(rows)
T.round(4).to_csv(os.path.join(C.CALIB_DIR, "synergy_ellis_cohort.csv"), index=False)
pd.set_option("display.width", 250)
print(T.round(3).to_string(index=False))
