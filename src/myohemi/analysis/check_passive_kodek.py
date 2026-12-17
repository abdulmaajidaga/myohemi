"""
Diagnostic (no model change): MyoArm's passive elbow moment in Kodek & Munih 2003's protocol.

Kodek T, Munih M (2003) Technol Health Care 11:89-103: 6 healthy men, relaxed, a robot moving the
hand in the sagittal plane; passive elbow moment (gravity removed, not zeroed) over elbow 0-110 deg
at shoulder angles q1 = -69, -40, -16, +10, +36 deg from the horizontal (positive up), i.e. shoulder
flexion about 90 + q1 = 21, 50, 74, 100, 126 deg (convention: notes/passive_elbow_literature.md,
marked CHECK there). Values read off their figures (+-0.3 Nm): arm low (q1 -69/-40, Fig. 7, one
subject; Fig. 9, 6 subjects at q1 ~ -63) -1 to +2.6 Nm; shoulder at or above horizontal (q1 -16/+10/
+36, one subject) about 3.5-4.1 Nm extension at elbow 90-105 deg (upper branch of the hysteresis loop).

Model: reference subject (scale 1), plane of elevation 90 deg (sagittal), shoulder rotation 0,
forearm neutral, all activations 0; the passive torque of every muscle on the elbow DOF. Reported as
Kodek's sign: + = extension moment (resists flexion).

    python -m myohemi.analysis.check_passive_kodek        # -> output/diagnostics/passive_kodek.csv
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

from myohemi.analysis.check_passive_triceps import OUT, TRI, Probe
from myohemi.models.seated import seated_model

SHOULDER_FLEXION = {-69: 21.0, -40: 50.0, -16: 74.0, 10: 100.0, 36: 126.0}
ELBOWS = np.arange(0, 141, 10)


def main():
    m = seated_model(1.0, 1.0)
    pr = Probe(m)
    tri = [pr.names.index(n) for n in TRI]
    rows = []
    for q1, elv in SHOULDER_FLEXION.items():
        for e in ELBOWS:
            x = pr.x(elv_angle=90.0, shoulder_elv=elv, shoulder_rot=0.0, elbow_flexion=float(e))
            r = pr.evaluate(x)
            f = pr.forearm_z(x)
            rows.append(dict(q1_deg=q1, shoulder_elv=elv, elbow_flexion=int(e),
                             extension_moment_Nm=-float(r["tau_elbow"].sum()),
                             triceps_extension_Nm=-float(r["tau_elbow"][tri].sum()),
                             TRIlong_L=float(r["L"][pr.names.index("TRIlong")]),
                             forearm_lateral=float(f[0])))
    T = pd.DataFrame(rows)
    os.makedirs(OUT, exist_ok=True)
    T.to_csv(os.path.join(OUT, "passive_kodek.csv"), index=False)
    piv = T.pivot(index="elbow_flexion", columns="shoulder_elv", values="extension_moment_Nm")
    print("Model passive elbow EXTENSION moment (Nm; + resists flexion), sagittal plane, rot 0")
    print(piv.round(1).to_string())
    print("\nTriceps part:")
    print(T.pivot(index="elbow_flexion", columns="shoulder_elv",
                  values="triceps_extension_Nm").round(1).to_string())
    print("\nmax |forearm lateral component| (0 = forearm in the sagittal plane):",
          round(T.forearm_lateral.abs().max(), 2))


if __name__ == "__main__":
    main()
