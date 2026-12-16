"""Are Dewald & Beer's 0.85 anchor and Ellis et al. 2007's dual task compatible on this model?
Fit gain g and saturation e_s of drive = g * min(e/e_s, 1) to Ellis's 4 stroke extension values
alone (no Dewald constraint); report the implied secondary flexion on Dewald's test.
    OMP_NUM_THREADS=1 python -m myohemi.analysis.synergy_ellis_twoparam"""
import os
import numpy as np, pandas as pd
from myohemi.analysis import synergy_saturation_ellis as E
from myohemi.controller import calibrate as C
from myohemi.controller.drinking import WEAKNESS_PROFILE
from myohemi.impairment.strength import apply_strength, fit_strength
from myohemi.models.seated import seated_model

m = seated_model()
apply_strength(m, fit_strength(m, profile=WEAKNESS_PROFILE)[0])
Ps = {pos: E.problem(m, pose) for pos, pose in C.ELLIS_POSITIONS.items()}
meas = {(p, l): C.ELLIS_DUAL[("stroke", p, "extension")][i] for p in Ps for i, l in ((0, 0.25), (2, 0.75))}

def res(g, e_s):
    T = E.dual_task(Ps, g, e_s, levels=(0.25, 0.75))
    return np.array([T.query("position == @p and level == @l").extension.iloc[0] - v for (p, l), v in meas.items()])

rows = []
for g in np.r_[0.05:0.95:0.05]:
    for e_s in np.r_[0.05:1.05:0.05]:
        r = res(g, e_s)
        rows.append(dict(gain=g, e_s=e_s, sse=float(r @ r), **{f"res_{p}_{int(100*l)}": v for (p, l), v in zip(meas, r)},
                         dewald_secondary=E.dewald_secondary(m, g * min(1.0 / e_s, 1.0))))
S = pd.DataFrame(rows)
S.round(5).to_csv(os.path.join(C.CALIB_DIR, "synergy_ellis_twoparam_surface.csv"), index=False)
pd.set_option("display.width", 250)
print(S.nsmallest(12, "sse").round(3).to_string(index=False))
print("\nbest sse per gain:")
print(S.loc[S.groupby("gain").sse.idxmin()].round(3).to_string(index=False))
