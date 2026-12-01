"""Sideways lean at the sip: cost split (arm muscles / trunk / neck / passive) and arm geometry, lean free vs held 0."""
import os
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd, mujoco
import myohemi.controller.drinking as D
from myohemi.models.seated import TRUNK_ACTUATORS

_last = {}
class Cap(D.Posture):
    def __init__(self, *a, **k):
        super().__init__(*a, **k); _last["P"] = self
D.Posture = Cap

def one(args):
    trial, model, lean = args
    task = D.trial_tasks("stroke", trial)
    wk, dfc = {"healthy": (None, D.DEFICITS["healthy"]), "stroke": (D.WEAKNESS_PROFILE, D.DEFICITS["stroke"]),
               "weak_only": (D.WEAKNESS_PROFILE, D.DEFICITS["healthy"]), "syn_only": (None, D.DEFICITS["stroke"])}[model]
    fix = None if lean is None else {"trunk_lateral_lean": lean}
    r = D.predict(task, "drink", D.W_FROZEN, 0.25, trunk_factor=D.TRUNK_FACTOR_FROZEN, weakness=wk,
                  rim_height=D.RIM_HEIGHT_FROZEN, fix=fix, **dfc)
    P = _last["P"]; m = P.m; x = r["x"]
    P.set(x); mujoco.mj_forward(m, P.d)
    a, cost, res, lam = P.activations(x)
    per = P.c * (a ** 2 + P.w * a / (1 - a))
    nm = len(P.muscles); nt = len(TRUNK_ACTUATORS)
    names = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, i) for i in P.act]
    b = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, n)
    hum, uln, thx = P.d.xpos[b("humerus")], P.d.xpos[b("ulna")], P.d.xpos[b("chest")] if b("chest") >= 0 else None
    u = (uln - hum) / np.linalg.norm(uln - hum)
    top = sorted(zip(per[:nm], names[:nm]), reverse=True)[:5]
    row = dict(trial=trial, model=model, lean_set="free" if lean is None else lean, ok=r["ok"], cost=r["cost"],
               c_arm=per[:nm].sum(), c_trunk=per[nm:nm + nt].sum(), c_neck=per[nm + nt:].sum(), c_passive=P.passive_load_cost(x),
               hum_world_elev=np.degrees(np.arccos(-u[2])), hum_world_lat=np.degrees(np.arctan2(-u[0], np.hypot(u[1], u[2]))),
               top=" ".join(f"{n}:{v:.2f}" for v, n in top),
               **{k: r["pred"][k] for k in ("shoulder_elv", "elv_angle", "elbow_flexion", "trunk_lateral", "trunk_axial", "neck_flexion", "wrist_up_mm", "wrist_medial_mm", "wrist_forward_mm")})
    return row

if __name__ == "__main__":
    args = [(t, mdl, ln) for t in D.cohort_trials("stroke", first_only=True) for mdl, ln in (("weak_only", None), ("syn_only", None))]
    with ProcessPoolExecutor(max_workers=os.cpu_count(), initializer=D._one_thread) as ex:
        T = pd.DataFrame(list(ex.map(one, args)))
    T.to_csv(os.path.join(D.get_path("output_dir"), "posture", "diagnostics", "lean_parts_split.csv"), index=False)
    pd.set_option("display.width", 250)
    print(T.groupby(["model", "lean_set"]).mean(numeric_only=True).round(2).T.to_string())
    print(T[["trial", "model", "lean_set", "top"]].to_string())
