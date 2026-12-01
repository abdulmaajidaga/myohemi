"""
Why the model does not lower the arm at Drink (decision.md 14, reorganisation 2026-12-01).

    python -m myohemi.analysis.drink_diagnostic     # -> output/posture/diagnostics/drink_lowered_arm.csv

The patients drink with the shoulder 18.8 deg less elevated than the healthy subjects; the
stroke model barely lowers it. For each patient's first trial, the sip (Drink) is solved with the
healthy model and the stroke model (core deficits, drinking.DEFICITS), each (a) free and (b) with
shoulder elevation held at the patient's measured value. The cost difference (b) - (a) is the
price the model puts on the patients' lowered arm; the rest of solution (b) shows how the model
then keeps the lips on the rim (trunk, elbow, neck, wrist height).
"""
from __future__ import annotations

import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from myohemi.utils.config import get_path
from myohemi.controller.drinking import (DEFICITS, NECK_SIP_DEG, RIM_HEIGHT_FROZEN, TRUNK_FACTOR_FROZEN, W_FROZEN,
                                         WEAKNESS_PROFILE, _one_thread, cohort_trials, predict, trial_tasks)

MEASURES = ("shoulder_elv", "elv_angle", "shoulder_rot", "elbow_flexion", "pro_sup", "trunk_forward", "trunk_lateral",
            "trunk_axial", "trunk_displacement_mm", "wrist_up_mm", "wrist_forward_mm", "wrist_medial_mm", "neck_flexion",
            "a_deltoid_clavicular", "a_biceps", "a_triceps")


def _one(args):
    group, trial, model, held = args
    task = trial_tasks(group, trial)
    meas = task["phases"]["drink"]["measured"]
    weakness, deficits = (None, DEFICITS["healthy"]) if model == "healthy" else (WEAKNESS_PROFILE, DEFICITS["stroke"])
    fix = {"shoulder_elv": meas["shoulder_elv"]} if held else None
    r = predict(task, "drink", W_FROZEN, 0.25, trunk_factor=TRUNK_FACTOR_FROZEN, weakness=weakness,
                rim_height=RIM_HEIGHT_FROZEN, neck_deg=NECK_SIP_DEG, fix=fix, **deficits)
    row = dict(group=group, trial=trial, subject=trial.split("_")[0], model=model, shoulder_held=held,
               ok=r["ok"], cost=r["cost"], residual=r["residual"])
    row.update({f"pred_{k}": r["pred"].get(k, np.nan) for k in MEASURES})
    row.update({f"meas_{k}": meas.get(k, np.nan) for k in MEASURES})
    return row


def run(jobs=None, groups=("stroke",)):
    args = [(g, t, model, held) for g in groups for t in cohort_trials(g, first_only=True)
            for model in ("healthy", "stroke") for held in (False, True)]
    with ProcessPoolExecutor(max_workers=jobs or os.cpu_count(), initializer=_one_thread) as ex:
        T = pd.DataFrame(list(ex.map(_one, args)))
    out = os.path.join(get_path("output_dir"), "posture", "diagnostics", "drink_lowered_arm.csv")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    T.round(5).to_csv(out, index=False)
    return T


def _neck(args):
    group, trial, model, neck = args
    task = trial_tasks(group, trial)
    meas = task["phases"]["drink"]["measured"]
    weakness, deficits = (None, DEFICITS["healthy"]) if model == "healthy" else (WEAKNESS_PROFILE, DEFICITS["stroke"])
    r = predict(task, "drink", W_FROZEN, 0.25, trunk_factor=TRUNK_FACTOR_FROZEN, weakness=weakness,
                rim_height=RIM_HEIGHT_FROZEN, neck_deg=neck, **deficits)
    row = dict(group=group, trial=trial, subject=trial.split("_")[0], model=model,
               neck_setting="free" if neck is None else neck, ok=r["ok"], cost=r["cost"])
    row.update({f"pred_{k}": r["pred"].get(k, np.nan) for k in MEASURES})
    row.update({f"meas_{k}": meas.get(k, np.nan) for k in MEASURES})
    return row


def run_neck(necks=(None, 20.0, 30.0, 40.0), jobs=None, groups=("healthy", "stroke")):
    """The sip with the head held at other flexion angles (or free; NECK_SIP_DEG = 10 is the main
    run): how far the arm comes down as the head comes down to the glass. MHH has no head
    markers, so the patients' head angle is unknown; this gives the head flexion that would
    account for their lowered arm, a prediction to test."""
    args = [(g, t, model, n) for g in groups for t in cohort_trials(g, first_only=True)
            for model in (("healthy",) if g == "healthy" else ("healthy", "stroke")) for n in necks]
    with ProcessPoolExecutor(max_workers=jobs or os.cpu_count(), initializer=_one_thread) as ex:
        T = pd.DataFrame(list(ex.map(_neck, args)))
    out = os.path.join(get_path("output_dir"), "posture", "diagnostics", "drink_neck_sweep.csv")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    T.round(5).to_csv(out, index=False)
    return T


def _lean(args):
    group, trial, lateral, neck = args
    task = trial_tasks(group, trial)
    meas = task["phases"]["drink"]["measured"]
    fix = None if lateral is None else {"trunk_lateral_lean": lateral}
    r = predict(task, "drink", W_FROZEN, 0.25, trunk_factor=TRUNK_FACTOR_FROZEN, weakness=WEAKNESS_PROFILE,
                rim_height=RIM_HEIGHT_FROZEN, neck_deg=neck, fix=fix, **DEFICITS["stroke"])
    row = dict(group=group, trial=trial, subject=trial.split("_")[0], model="stroke",
               lateral_setting="free" if lateral is None else lateral, neck_setting="free" if neck is None else neck,
               ok=r["ok"], cost=r["cost"])
    row.update({f"pred_{k}": r["pred"].get(k, np.nan) for k in MEASURES})
    row.update({f"meas_{k}": meas.get(k, np.nan) for k in MEASURES})
    return row


def run_lean(laterals=(None, 0.0, -5.0), necks=(NECK_SIP_DEG, None), jobs=None):
    """The stroke model's sideways trunk lean at the sip (-15 to -24 deg; patients -4 to +4):
    the trunk's lateral-lean coordinate held (deg; None = free) with the neck at 10 deg or free."""
    args = [("stroke", t, lat, n) for t in cohort_trials("stroke", first_only=True) for lat in laterals for n in necks]
    with ProcessPoolExecutor(max_workers=jobs or os.cpu_count(), initializer=_one_thread) as ex:
        T = pd.DataFrame(list(ex.map(_lean, args)))
    out = os.path.join(get_path("output_dir"), "posture", "diagnostics", "drink_trunk_lean.csv")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    T.round(5).to_csv(out, index=False)
    return T


def _elev(args):
    group, trial, model, elv = args
    task = trial_tasks(group, trial)
    weakness, deficits = (None, DEFICITS["healthy"]) if model == "healthy" else (WEAKNESS_PROFILE, DEFICITS["stroke"])
    r = predict(task, "drink", W_FROZEN, 0.25, trunk_factor=TRUNK_FACTOR_FROZEN, weakness=weakness,
                rim_height=RIM_HEIGHT_FROZEN, neck_deg=None, fix={"shoulder_elv": elv}, **deficits)
    row = dict(group=group, trial=trial, subject=trial.split("_")[0], model=model, elevation=elv, ok=r["ok"],
               cost=r["cost"])
    row.update({f"pred_{k}": r["pred"].get(k, np.nan) for k in MEASURES})
    return row


def run_elevation(elevations=(45.0, 50.0, 55.0, 60.0, 65.0, 70.0, 75.0), jobs=None):
    """Cost of the sip (neck free) against shoulder elevation held at each value, healthy and
    stroke models on the patients' first trials: how much the model gains by raising the arm."""
    args = [("stroke", t, model, e) for t in cohort_trials("stroke", first_only=True)
            for model in ("healthy", "stroke") for e in elevations]
    with ProcessPoolExecutor(max_workers=jobs or os.cpu_count(), initializer=_one_thread) as ex:
        T = pd.DataFrame(list(ex.map(_elev, args)))
    out = os.path.join(get_path("output_dir"), "posture", "diagnostics", "drink_elevation_cost.csv")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    T.round(5).to_csv(out, index=False)
    return T


def _protract(args):
    group, trial, model, d_mm = args
    from myohemi.models import seated
    x, y, z = seated.MOUTH
    seated.MOUTH = (x, y - d_mm / 1000.0, z)           # anterior = -Y: the lips moved forward on the head
    try:
        task = trial_tasks(group, trial)
        meas = task["phases"]["drink"]["measured"]
        weakness, deficits = (None, DEFICITS["healthy"]) if model == "healthy" else (WEAKNESS_PROFILE, DEFICITS["stroke"])
        r = predict(task, "drink", W_FROZEN, 0.25, trunk_factor=TRUNK_FACTOR_FROZEN, weakness=weakness,
                    rim_height=RIM_HEIGHT_FROZEN, **deficits)
    finally:
        seated.MOUTH = (x, y, z)
    row = dict(group=group, trial=trial, subject=trial.split("_")[0], model=model, mouth_forward_mm=d_mm, ok=r["ok"],
               cost=r["cost"])
    row.update({f"pred_{k}": r["pred"].get(k, np.nan) for k in MEASURES})
    row.update({f"meas_{k}": meas.get(k, np.nan) for k in MEASURES})
    return row


def run_protraction(shifts=(0.0, 20.0, 40.0), jobs=None):
    """Upper bound for a forward head (protraction): the lips moved forward on the head by d mm
    (free: no neck-muscle cost, head mass not moved), core neck and rim. Patients' first trials,
    healthy and stroke models. If even a free forward head does not lower the stroke model's
    shoulder or remove its sideways lean, modelling protraction cannot."""
    args = [("stroke", t, model, d) for t in cohort_trials("stroke", first_only=True)
            for model in ("healthy", "stroke") for d in shifts]
    with ProcessPoolExecutor(max_workers=jobs or os.cpu_count(), initializer=_one_thread) as ex:
        T = pd.DataFrame(list(ex.map(_protract, args)))
    out = os.path.join(get_path("output_dir"), "posture", "diagnostics", "drink_protraction_bound.csv")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    T.round(5).to_csv(out, index=False)
    return T


def summary(T):
    """Per model: free vs held means, and the cost of holding the measured elevation."""
    cols = ["cost", "pred_shoulder_elv", "pred_elv_angle", "pred_elbow_flexion", "pred_trunk_forward",
            "pred_neck_flexion", "pred_wrist_up_mm", "pred_a_deltoid_clavicular", "meas_shoulder_elv",
            "meas_elbow_flexion", "meas_trunk_forward", "meas_wrist_up_mm"]
    S = T[T.ok].groupby(["model", "shoulder_held"])[cols].mean()
    W = T.pivot_table(index=["subject", "model"], columns="shoulder_held", values="cost")
    W["price"] = W[True] - W[False]
    W["price_pct"] = 100 * W["price"] / W[False]
    return S, W


def main():
    T = run()
    S, W = summary(T)
    pd.set_option("display.width", 250)
    print(T.groupby(["model", "shoulder_held"]).ok.agg(["sum", "count"]))
    print(S.round(2).T.to_string())
    print(W.round(3).to_string())


if __name__ == "__main__":
    main()
