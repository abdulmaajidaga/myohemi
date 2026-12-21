"""Dewald & Beer's secondary elbow flexion test on the healthy model with every muscle free (review R3 T2,
decision.md 18; no model change).

The core test (calibrate.secondary_elbow_flexion) commands every muscle with a positive abduction action, so a
healthy model without synergy scores 0 by construction. Here the command is the solution of a linear
programme: (P1) maximal abduction moment, every other moment free; (P2) the same with the shoulder's
flexion-extension and rotation moments held at 0. Dewald & Beer's controls scored 0.44 (Fig. 4). Run on the
reference model and on each healthy cohort subject's scaled model (first trial's scales).

    OMP_NUM_THREADS=1 python -m myohemi.analysis.dewald_free_test
"""
from __future__ import annotations

import os

import pandas as pd

from myohemi.controller import calibrate as C
from myohemi.controller import drinking as D
from myohemi.models.seated import seated_model
from myohemi.utils.config import get_path


def main():
    cc = D.DEFICITS["healthy"]["cocontraction"]
    rows = []
    models = [("reference", 1.0, 1.0)]
    for t in D.cohort_trials("healthy", first_only=True):
        task = D.trial_tasks("healthy", t)
        models.append((t.split("_")[0], task["s_upper"], task["s_fore"]))
    for subject, su, sf in models:
        m = seated_model(su, sf)
        core, ci = C.secondary_elbow_flexion(m, None, cc)
        row = dict(subject=subject, s_upper=su, s_fore=sf, core_test=core, core_abduction_Nm=ci["abduction"])
        for name, hold in (("P1_free", False), ("P2_pure_abduction", True)):
            f, info = C.secondary_elbow_flexion_free(m, cc, hold_other=hold)
            row.update({f"{name}": f, f"{name}_abduction_Nm": info["abduction"], f"{name}_elbow_Nm": info["elbow"],
                        f"{name}_muscles": " ".join(f"{k}:{v:g}" for k, v in info["commanded"].items())})
        rows.append(row)
    O = pd.DataFrame(rows)
    out = os.path.join(get_path("output_dir"), "paper")
    os.makedirs(out, exist_ok=True)
    O.round(5).to_csv(os.path.join(out, "dewald_free_test.csv"), index=False)
    S = O[O.subject != "reference"]
    print(O[["subject", "core_test", "P1_free", "P2_pure_abduction"]].round(3).to_string(index=False))
    print("healthy subjects (n=%d): P1 range %.3f..%.3f, P2 range %.3f..%.3f; Dewald controls 0.44"
          % (len(S), S.P1_free.min(), S.P1_free.max(), S.P2_pure_abduction.min(), S.P2_pure_abduction.max()))


if __name__ == "__main__":
    main()
