"""Certification of the core Drink optima, and the trunk moment split (review R3 T3, decision.md 18; no
model change).

J*(x) + J_pas(x) is piecewise smooth: an antagonist pair whose actuators are both off has a dead zone
(the reserve term's slope w at zero activation), so the optimum can sit at a kink where SLSQP's
termination is not a KKT certificate. For every core Drink optimum (both models, every cohort trial):

1. the optimum is re-solved as in the full model (12 starts) and checked against full_model_drivecap.csv;
2. trunk moment split: per trunk joint the gravity load, the passive tissue moment and the actuator moment;
3. 200 random feasible perturbations (null space of the equality constraints' Jacobian, steps 0.5 and 2 deg,
   projected back by Gauss-Newton, kept if every bound and inequality holds): share that lowers the cost,
   largest decrease; if any, SLSQP from the best perturbed point and the posture change;
4. re-solve from the optimum with a smoothed reserve (Posture(reserve="smooth"), eps 0.01): largest
   posture change and the change of the three readouts.

    OMP_NUM_THREADS=1 python -m myohemi.analysis.certify_optima [--jobs 3]
"""
from __future__ import annotations

import argparse
import os
from concurrent.futures import ProcessPoolExecutor

import mujoco
import numpy as np
import pandas as pd

from myohemi.controller import drinking as D
from myohemi.controller.posture import sip_tilt
from myohemi.models.seated import TRUNK_JOINTS
from myohemi.utils.config import get_path

N_PERTURB = 200
STEPS_DEG = (0.5, 2.0)
SEED = 20261221
READOUTS = ("shoulder_elv", "wrist_up_mm", "trunk_lateral")


def core_args(group):
    weakness = D.WEAKNESS_PROFILE if group == "stroke" else None
    return dict(w=D.W_FROZEN, glass_drink=0.25, trunk_factor=D.TRUNK_FACTOR_FROZEN, weakness=weakness,
                rim_height=D.RIM_HEIGHT_FROZEN, neck_deg=D.NECK_CORE, **D.deficits(group))


def objective(P, x):
    return P.activations(x)[1] + P.passive_load_cost(x)


def constraints(P, rim, tilt):
    eq = lambda x: np.r_[P.rim(x, rim, tilt)[0], P.grip_axis(x)[0]]
    ineq = lambda x: np.r_[P.rim(x, rim, tilt)[1], P.grip_axis(x)[2:]]
    return eq, ineq


def perturb(P, x, rim, rng):
    """Random feasible perturbations around x: (share lower, largest decrease, best point, n kept)."""
    tilt = sip_tilt()
    eq, ineq = constraints(P, rim, tilt)
    free = np.where(P.lo < P.hi)[0]
    J0 = objective(P, x)

    def jac(v):
        return np.array([(eq(v + e * 1e-7) - eq(v - e * 1e-7)) / 2e-7 for e in np.eye(len(v))[free]]).T

    _, sv, Vt = np.linalg.svd(jac(x))
    rank = int(np.sum(sv > 1e-8 * sv[0]))
    N = Vt[rank:].T                                    # null space (free coordinates)
    out = []
    for step in STEPS_DEG:
        for _ in range(N_PERTURB // len(STEPS_DEG)):
            dvec = N @ rng.standard_normal(N.shape[1])
            v = x.copy()
            v[free] += np.radians(step) * dvec / np.linalg.norm(dvec)
            for _ in range(30):                        # Gauss-Newton back onto the equality constraints
                e = eq(v)
                if np.max(np.abs(e)) < 1e-11:
                    break
                v[free] -= np.linalg.lstsq(jac(v), e, rcond=None)[0]
            if np.max(np.abs(eq(v))) > 1e-9 or np.any(v < P.lo - 1e-12) or np.any(v > P.hi + 1e-12) \
                    or np.any(ineq(v) < -1e-9):
                continue
            out.append((step, objective(P, v) - J0, v))
    dJ = np.array([o[1] for o in out])
    best = min(out, key=lambda o: o[1]) if out else None
    return dict(n_kept=len(out), share_lower=float(np.mean(dJ < -1e-9)) if len(out) else np.nan,
                largest_decrease=float(-dJ.min()) if len(out) else np.nan,
                largest_decrease_rel=float(-dJ.min() / J0) if len(out) else np.nan,
                smallest_increase=float(dJ[dJ > -1e-9].min()) if np.any(dJ > -1e-9) else np.nan,
                null_dim=int(N.shape[1])), best, J0


def trunk_split(P, x, u):
    """Gravity load, passive tissue moment and actuator moment (N m) at each trunk joint at x."""
    m, d = P.m, P.d
    A, c = P.statics(x)
    P.set(x)
    d.act[:] = 0.0
    d.ctrl[:] = 0.0
    mujoco.mj_forward(m, d)
    tau_p = P.passive_torques(d.qpos[P.passive_qadr])
    nm = len(P.muscles)
    rows = {}
    for j in TRUNK_JOINTS:
        k = P.names.index(j)
        dof = m.jnt_dofadr[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, j)]
        pas = float(tau_p[P.passive_joints.index(j)])
        act = float(A[k] @ u)
        acts = [float(u[nm + i]) for i, (name, (jj, _)) in enumerate(_torque_act(P).items()) if jj == j]
        rows[j] = dict(gravity=float(d.qfrc_bias[dof]), passive=pas, actuator=act,
                       residual=float(c[k] - act), actuator_activations=acts)
    return rows


def _torque_act(P):
    from myohemi.models.seated import NECK_ACTUATORS, TRUNK_ACTUATORS
    return {**TRUNK_ACTUATORS, **(NECK_ACTUATORS if P.has_neck else {})}


def _job(item):
    group, trial = item
    task = D.trial_tasks(group, trial)
    kw = core_args(group)
    w, glass = kw.pop("w"), kw.pop("glass_drink")
    res = D.predict(task, "drink", w, glass, **kw)
    P, x, u = res["posture"], res["x"], res["u"]
    row = dict(group=group, trial=trial, subject=trial.split("_")[0], ok=res["ok"], cost=res["cost"],
               **{f"pred_{k}": res["pred"][k] for k in READOUTS})
    split = trunk_split(P, x, u)
    for j, v in split.items():
        for k, val in v.items():
            row[f"{j}_{k}"] = val if k != "actuator_activations" else " ".join(f"{a:.4g}" for a in val)
    rng = np.random.default_rng(SEED + sum(map(ord, trial)))
    pert, best, J0 = perturb(P, x, D.RIM_HEIGHT_FROZEN, rng)
    row.update({f"perturb_{k}": v for k, v in pert.items()}, J_star=J0)
    row["perturb_resolve_max_dx_deg"] = np.nan
    if best is not None and best[1] < -1e-9:           # a lower feasible point: re-solve from it
        r = P.solve(None, best[2], sagittal=True, rim_height=D.RIM_HEIGHT_FROZEN)
        free = P.lo < P.hi
        row.update(perturb_resolve_ok=r["ok"], perturb_resolve_cost=r["cost"],
                   perturb_resolve_max_dx_deg=float(np.degrees(np.abs(r["x"] - x)[free]).max()))
    start = {n: float(np.degrees(v)) for n, v in zip(res["names"], x)}
    sm = D.predict(task, "drink", w, glass, starts=[start], reserve="smooth", reserve_eps=0.01, **kw)
    free = P.lo < P.hi
    row.update(smooth_ok=sm["ok"], smooth_max_dx_deg=float(np.degrees(np.abs(sm["x"] - x)[free]).max()),
               smooth_dx_coord=res["names"][int(np.argmax(np.abs(sm["x"] - x) * free))],
               **{f"smooth_d_{k}": sm["pred"][k] - res["pred"][k] for k in READOUTS})
    return row


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--trials", nargs="*", help="subset (for a quick check)")
    a = ap.parse_args(argv)
    # first trial per subject: the Drink target is task-defined, so a subject's trials share one optimum
    # (within-subject range 0 in full_model.csv; decision.md 18, 2026-12-22)
    items = [(g, t) for g in ("healthy", "stroke") for t in D.cohort_trials(g, first_only=True)]
    if a.trials:
        items = [it for it in items if it[1] in a.trials]
    with ProcessPoolExecutor(max_workers=a.jobs, initializer=D._one_thread) as ex:
        rows = list(ex.map(_job, items))
    O = pd.DataFrame(rows)
    ref = pd.read_csv(os.path.join(get_path("output_dir"), "posture", "full_model_drivecap.csv"))
    ref = ref[(ref.phase == "drink") & ((ref.group == "healthy") | (ref.weakness.fillna("none") != "none"))]
    M = O.merge(ref[["trial", "group"] + [f"pred_{k}" for k in READOUTS]], on=["trial", "group"], suffixes=("", "_ref"))
    O["reproduces_full_model_drivecap"] = np.isclose(M[[f"pred_{k}" for k in READOUTS]].to_numpy().round(5),
                                                     M[[f"pred_{k}_ref" for k in READOUTS]].to_numpy(), atol=2e-5).all(1)
    out = os.path.join(get_path("output_dir"), "paper")
    os.makedirs(out, exist_ok=True)
    name = "certify_optima.csv" if not a.trials else "certify_optima_subset.csv"
    O.round(6).to_csv(os.path.join(out, name), index=False)
    with pd.option_context("display.width", 220, "display.max_columns", 40):
        print(O[["group", "trial", "ok", "reproduces_full_model_drivecap", "perturb_n_kept", "perturb_share_lower",
                 "perturb_largest_decrease", "perturb_resolve_max_dx_deg", "smooth_max_dx_deg", "smooth_dx_coord",
                 "smooth_d_shoulder_elv", "smooth_d_trunk_lateral"]].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
