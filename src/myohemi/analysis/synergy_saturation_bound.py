"""Bound test for a saturating flexor synergy (diagnostic, no model change).

Fully saturated synergy: the synergy targets (exactly PostureSynergy's target set: impairment.synergy
.target_muscles groups elbow_flexor (with both biceps heads), forearm_supinator, wrist_flexor) receive
a CONSTANT involuntary drive K, independent of abduction effort. As in the chained stages, it passes
through the co-contraction stage: received drive = (I + C_cc)(u + K e_T). Its generalised torque is
moved to the right-hand side of the equilibrium; effort is still charged on the voluntary command u.
Everything else is the core stroke model (Dewald weakness, co-contraction 0.250, linear synergy OFF),
Drink sip, rim RIM_HEIGHT_FROZEN, neck free, patients' first trials.

K = 0 must reproduce the stroke model without synergy (weakness + co-contraction:
lean_parts_split.csv, model weak_only).

    OMP_NUM_THREADS=1 python -m myohemi.analysis.synergy_saturation_bound
"""
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import mujoco
import numpy as np
import pandas as pd

import myohemi.controller.drinking as D
from myohemi.impairment.synergy import PostureSynergy, target_muscles

GROUPS = ("elbow_flexor", "forearm_supinator", "wrist_flexor")    # = DEFICITS["stroke"]["synergy"] keys
KS = (0.0, 0.15, 0.30, 0.45)
_last = {}


class ConstantDrive(D.Posture):
    """Posture with a constant involuntary drive K on the synergy targets (in place of the linear synergy)."""
    K = 0.0

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        if self.synergy is not None:
            raise ValueError("ConstantDrive replaces the linear synergy: pass synergy=None")
        # as PostureSynergy: target_muscles(m, pose=REFERENCE_POSE); C[targets[t], :] += k * row per group,
        # so a muscle in two groups would get 2k -- replicated by adding K per group
        tg = target_muscles(self.m)
        pos = {int(a): i for i, a in enumerate(self.act)}
        self.kvec = np.zeros(len(self.act))
        for t in GROUPS:
            for i in tg[t]:
                self.kvec[pos[int(i)]] += self.K
        self.target_names = sorted({mujoco.mj_id2name(self.m, mujoco.mjtObj.mjOBJ_ACTUATOR, int(i))
                                    for t in GROUPS for i in tg[t]})
        _last["P"] = self

    def statics(self, x):
        A, c = super().statics(x)
        if self.contacts:
            raise NotImplementedError("constant drive written for the point-mass glass only")
        # A = G^T (R^T dF) (I + C_cc) per unit command: the constant drive's torque is A @ kvec
        return A, c - A @ self.kvec

    def drive(self, u, x=None):
        if x is not None:
            self.statics(x)
        return self.Mc @ (u + self.kvec)


D.Posture = ConstantDrive
KEYS = ("shoulder_elv", "elv_angle", "elbow_flexion", "pro_sup", "trunk_lateral", "trunk_forward", "trunk_axial",
        "neck_flexion", "wrist_up_mm", "wrist_forward_mm", "wrist_medial_mm")


def one(args):
    trial, K = args
    ConstantDrive.K = K
    task = D.trial_tasks("stroke", trial)
    t0 = time.time()
    r = D.predict(task, "drink", D.W_FROZEN, 0.25, trunk_factor=D.TRUNK_FACTOR_FROZEN, weakness=D.WEAKNESS_PROFILE,
                  rim_height=D.RIM_HEIGHT_FROZEN, neck_deg=D.NECK_CORE,
                  cocontraction=D.DEFICITS["stroke"]["cocontraction"], synergy=None)
    P = _last["P"]
    x = r["x"]
    P.statics(x)
    a, cost, res, lam = P.activations(x)
    nm = len(P.muscles)
    recv = P.Mc @ (a + P.kvec)
    # the abduction effort the linear synergy would see for this command (diagnostic only)
    S = PostureSynergy(P.m, {})
    P.set(x)
    mujoco.mj_forward(P.m, P.d)
    w = S.weights(P.d)[P.act[:nm]]
    effort = float(w @ a[:nm] / S.W)
    return dict(trial=trial, K=K, ok=r["ok"], cost=r["cost"], residual=r["residual"], seconds=time.time() - t0,
                n_targets=len(P.target_names), max_received=float(recv[:nm].max()),
                n_received_gt1=int(np.sum(recv[:nm] > 1.0)), abd_effort_linear_def=effort,
                **{k: r["pred"][k] for k in KEYS},
                **{"meas_" + k: task["phases"]["drink"]["measured"].get(k, np.nan) for k in KEYS})


if __name__ == "__main__":
    ks = tuple(float(k) for k in sys.argv[1:]) or KS
    trials = D.cohort_trials("stroke", first_only=True)
    args = [(t, k) for k in ks for t in trials]
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=min(12, len(args)), initializer=D._one_thread) as ex:
        T = pd.DataFrame(list(ex.map(one, args)))
    out = os.path.join(D.get_path("output_dir"), "posture", "diagnostics", "synergy_saturation_bound.csv")
    T.to_csv(out, index=False)
    pd.set_option("display.width", 250)
    print(f"{len(T)} solves, {T.ok.sum()} ok, {time.time() - t0:.0f} s -> {out}")
    print(T.round(2).to_string())
    print(T.groupby("K").mean(numeric_only=True).round(2).T.to_string())
