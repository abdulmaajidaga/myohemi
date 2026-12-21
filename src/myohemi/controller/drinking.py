"""
Drinking-task targets from the data, and posture predictions compared with the IK
(controller step 4, decision.md 11).

    python -m myohemi.controller.drinking --group healthy --w 1.0   # -> output/posture/

For each trial and labelled phase (Pick: hand at the glass on the table; Drink:
glass at the mouth):

* **Chair frame**: the IK pelvis (root) pose averaged over the rest frames (before
  Pick). The pelvis sits on the chair, so the chair frame is fixed for the trial.
* **Target**: the measured wrist (midpoint of WRA and WRB, the styloid markers)
  at the phase frame, averaged over +-5 frames (+-25 ms), expressed in the chair
  frame and placed into the seated model (whose pelvis is fixed at its root).
  Nothing else from the trial enters the prediction.
* **Reference**: the IK at the same frames (+-5): shoulder and elbow angles, and
  the trunk measured on the chest exactly as for the prediction (``trunk_measures``),
  relative to rest; the IK puts the trunk upright at rest, as the seated model is.

Task constraints (decision.md 11b; to be confirmed): at Pick the glass is upright
(grip line vertical); at Drink only sideways tilt is forbidden (the glass tilts
toward the face by an amount the cost decides). Glass mass: 0 at Pick (still on
the table), ``glass_drink`` kg at Drink (an assumption, tested by sensitivity).
"""
from __future__ import annotations

import argparse
import glob
import os
from concurrent.futures import ProcessPoolExecutor

import mujoco
import numpy as np
import pandas as pd

import myohemi.kinematics.ik as ik
from myohemi.controller.effort import effort_weights
from myohemi.controller.posture import Posture
from myohemi.data.audit import in_cohort, list_trials
from myohemi.models.seated import WRIST_JOINTS, seated_model
from myohemi.utils.config import get_path

PHASES = {"pick": 0, "drink": 1}           # index into the phase labels (Pick, Drink, Place)
HALF = 5                                   # +-5 frames (+-25 ms at 200 Hz)
ARM = ("elv_angle", "shoulder_elv", "shoulder_rot", "elbow_flexion", "pro_sup")
GENERIC_START = {"elv_angle": 45.0, "shoulder_elv": 30.0, "elbow_flexion": 60.0}   # deg; not from the data
# Frozen controller parameters (calibrated on the healthy subjects, decision.md 11d)
W_FROZEN, TRUNK_FACTOR_FROZEN = 0.3, 3.0
# Rim height of the glass above the MCP line for the task-defined Drink (sip), calibrated on the
# healthy subjects by leave-one-subject-out (decision.md 13).
# Head during the sip (decision.md 13): one angle for everyone, calibrated on the healthy subjects
# (leave-one-subject-out, grip at mid-glass): +10 deg (bowed). Nakatake et al. 2023's healthy
# change (-31.3 deg, tipped back) fitted the MHH arms worst. The grip (rim height) is the nominal
# mid-glass, not calibrated (head and grip act alike on the arm; only one can be fitted).
RIM_HEIGHT_FROZEN = 0.035   # refitted with the neck free (2026-12-01; leave-one-out 15/18, decision.md 14);
                            # 50 mm (nominal mid-glass) was used with the neck held at 10 deg
NECK_SIP_DEG = 10.0
# Core model (user decision 2026-12-01, option 1 of the Drink head diagnostic): the neck is free at
# the sip, so head flexion is a prediction. The fixed 10 deg (healthy calibration) suppressed the
# stroke model's head-down compensation (decision.md 14, Drink diagnostic). NECK_SIP_DEG stays for
# the calibrations that were run with it.
NECK_CORE = None
# Coupling deficits (decision.md 14), stages chained (synergy, then co-contraction). Normal
# co-contraction in both groups: 0.250 (healthy EMG gain, median 0.25; calibrated without a
# synergy). No obligatory synergy in the healthy model: Ellis et al. 2007's controls keep their
# elbow torque at every abduction level (user decision 2026-11-30). Stroke: Dewald weakness +
# synergy 0.891 (Dewald & Beer 2001 paretic 0.85), no co-contraction excess.
# Core model (decision.md 14, reorganisation 2026-12-01): weakness, synergy and elbow
# co-contraction; the glass is a point mass on the hand and the fingers are pinned.
DEFICITS = {
    "healthy": dict(cocontraction={("elbow_flexor", "elbow_extensor"): 0.250}),
    "stroke": dict(cocontraction={("elbow_flexor", "elbow_extensor"): 0.250},   # no stroke excess (§14)
                   synergy={"elbow_flexor": 0.891, "forearm_supinator": 0.891, "wrist_flexor": 0.891}),
}
# Extensions, switchable, outside the core model (reported as sensitivity analyses):
# "grip": the glass held by friction in the full contact grasp (mu 1.0, provisional: it sets the
# stroke grip and the Pick elbow through the commands, §14) with normal grip -> wrist
# co-contraction (finger flexors -> wrist extensors -> FCR / FCU), calibrated on the healthy
# task-12 EMG (ECU/FDS 2.10, FCR/ECU 0.54, FCU/ECU 0.33; no stroke difference, §14).
GRIP = {"friction": 1.0}
GRIP_WRIST = {"wrist_extensor": 1.808, "FCR": 0.533, "FCU": 0.205}
EXTENSIONS = {"grip": dict(grip=GRIP, grip_wrist=GRIP_WRIST),
              # sensitivity (decision.md 15, 2026-12-17): MyoArm's passive triceps halved
              "triceps_passive_half": dict(passive_scale={"TRIlong": 0.5, "TRIlat": 0.5, "TRImed": 0.5})}


def deficits(group, extensions=()):
    """The group's coupling deficits (drinking.DEFICITS) plus the named EXTENSIONS."""
    out = dict(DEFICITS[group])
    for e in extensions:
        out.update(EXTENSIONS[e])
    return out
# Single-cohort stroke profile (decision.md 14): weakness and synergy both from Dewald & Beer
# 2001's 8 patients (strength ratios Table 2, secondary elbow flexion Fig. 4).
WEAKNESS_PROFILE = "dewald"
# Multi-start (decision.md 11c): fixed generic starts, not from the data.
START_GRID = [{"shoulder_elv": 30.0, "elbow_flexion": 60.0, "elv_angle": p, "pro_sup": f}
              for p in (20.0, 60.0, 100.0) for f in (-40.0, 40.0)]
# Task-defined Drink (sip) starts (decision.md 13): generic, hand near the face, not from the
# data; from START_GRID (elbow 60, arm low) most sip solves failed.
SIP_START_GRID = [{"shoulder_elv": 70.0, "elbow_flexion": 120.0, "elv_angle": p, "pro_sup": f, "neck_flexion": n}
                  for p in (20.0, 60.0, 100.0) for f in (-40.0, 40.0) for n in (0.0, 20.0)]
VALIDATION_MEASURES = ("shoulder_elv", "elbow_flexion", "trunk_forward", "trunk_lateral", "trunk_axial",
                       "trunk_displacement_mm")


def trunk_measures(m, d):
    """Chest orientation and position in the world (= chair) frame of a model state:
    forward tilt (+ forward), lateral tilt (+ to the right), axial heading (+ to the
    left), all deg, and chest origin position (m). Chest frame: x anterior, y up."""
    c = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "chest")
    R = d.xmat[c].reshape(3, 3)
    up, ant = R[:, 1], R[:, 0]
    return dict(trunk_forward=np.degrees(np.arctan2(-up[1], up[2])),
                trunk_lateral=np.degrees(np.arctan2(-up[0], up[2])),
                trunk_axial=np.degrees(np.arctan2(ant[0], -ant[1]))), d.xpos[c].copy()


def _wrist_measures(rel_mm):
    """Wrist relative to the shoulder centre (mm, chair axes): + medial, + forward, + up."""
    return {"wrist_medial_mm": rel_mm[0], "wrist_forward_mm": -rel_mm[1], "wrist_up_mm": rel_mm[2]}


def _ik_state(kin, row):
    x = np.array([row[n] / 1000.0 if n.startswith("root_t") else np.radians(row[n]) for n in kin.names])
    kin.set(x)
    mujoco.mj_forward(kin.m, kin.d)


def trial_tasks(group, trial, source=None):
    """Targets (seated-model world, m) and IK reference measures for each phase of one trial.

    source (optional; default the right-arm data): dict(ik_dir=..., labels={trial.csv: [P, D, Pl]},
    markers=callable(trial) -> prepared marker dict). Used for the mirrored left arms (decision.md 17);
    everything downstream of the data is identical."""
    source = source or {}
    ik_dir = source.get("ik_dir") or os.path.join(get_path("output_dir"), "ik4")
    rep = pd.read_csv(os.path.join(ik_dir, "ik_report.csv"))
    r = rep[rep.trial == trial].iloc[0]
    A = pd.read_csv(os.path.join(ik_dir, group, trial + ".csv"))
    labels = (source.get("labels") or ik._phase())[trial + ".csv"]
    M = (source["markers"](trial) if "markers" in source else
         ik.load_subject([os.path.join(get_path(f"data_{group}"), trial + ".csv")])[trial])
    kin = ik.Kin(ik.build_model(r.s_upper, r.s_fore), free_girdle=True)
    root = mujoco.mj_name2id(kin.m, mujoco.mjtObj.mjOBJ_BODY, "root")

    rest = A.iloc[:labels[0]]                                  # frames before Pick
    _ik_state(kin, rest.mean())
    p0, R0 = kin.d.xpos[root].copy(), kin.d.xmat[root].reshape(3, 3).copy()   # chair frame (lab)
    to_chair = lambda p: R0.T @ (p - p0)

    def chest_in_chair(row):
        _ik_state(kin, row)
        c = mujoco.mj_name2id(kin.m, mujoco.mjtObj.mjOBJ_BODY, "chest")
        Rc = R0.T @ kin.d.xmat[c].reshape(3, 3)
        up, ant = Rc[:, 1], Rc[:, 0]
        return (np.array([np.degrees(np.arctan2(-up[1], up[2])), np.degrees(np.arctan2(-up[0], up[2])),
                          np.degrees(np.arctan2(ant[0], -ant[1]))]), to_chair(kin.d.xpos[c]))
    rest_angles, rest_pos = chest_in_chair(rest.mean())

    seated_root = np.array([0.0, 0.0, 1.0])                    # seated model: pelvis fixed here, unrotated
    out = {}
    for phase, k in PHASES.items():
        f = labels[k]
        sl = slice(max(f - HALF, 0), f + HALF + 1)
        wrist_lab = 0.5 * (M["WRA"][sl] + M["WRB"][sl]).mean(axis=0) / 1000.0
        row = A.iloc[sl].mean()
        ang, pos = chest_in_chair(row)                  # leaves the IK at this phase's mean pose
        shoulder = to_chair(kin.d.xpos[mujoco.mj_name2id(kin.m, mujoco.mjtObj.mjOBJ_BODY, "humerus")])
        rel = 1000 * (to_chair(wrist_lab) - shoulder)   # wrist relative to the shoulder centre, mm
        out[phase] = dict(
            target=seated_root + to_chair(wrist_lab), frame=f,
            measured={**{a: row[a] for a in ARM},
                      "trunk_forward": ang[0] - rest_angles[0], "trunk_lateral": ang[1] - rest_angles[1],
                      "trunk_axial": ang[2] - rest_angles[2],
                      "trunk_displacement_mm": 1000 * -(pos - rest_pos)[1],   # anterior = -Y
                      **_wrist_measures(rel)})
    return dict(s_upper=r.s_upper, s_fore=r.s_fore, phases=out)


def scale_forces_s2(m, s_upper, s_fore):
    """Review R3 sensitivity (decision.md 18): each muscle's peak force (active gainprm[2] and passive
    biasprm[2]) x s^2, s = s_fore if the muscle's path ends on the forearm or hand (ulna / radius subtree),
    else s_upper. Returns {actuator name: s used}."""
    from myohemi.impairment.strength import _muscles
    fore = {mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, n) for n in ("ulna", "radius")} - {-1}

    def in_fore(b):
        while b > 0:
            if b in fore:
                return True
            b = m.body_parentid[b]
        return False
    used = {}
    for i in _muscles(m):
        t = m.actuator_trnid[i, 0]
        sites = [m.wrap_objid[k] for k in range(m.tendon_adr[t], m.tendon_adr[t] + m.tendon_num[t])
                 if m.wrap_type[k] == mujoco.mjtWrap.mjWRAP_SITE]
        s = s_fore if in_fore(m.site_bodyid[sites[-1]]) else s_upper
        if m.actuator_gainprm[i, 2] <= 0 or m.actuator_biasprm[i, 2] <= 0:
            raise ValueError("scale_forces_s2 needs explicit peak forces")
        m.actuator_gainprm[i, 2] *= s ** 2
        m.actuator_biasprm[i, 2] *= s ** 2
        used[mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, i)] = s
    return used


def predict(task, phase, w, glass_drink, trunk_strength=None, effort="pcsa", starts=None, trunk_factor=1.0,
            weakness=None, rim_height=None, free_wrist=None, wrist_passive=False, neck_deg=NECK_CORE,
            cocontraction=None, synergy=None, hold_wrist=True, grip=None, grip_wrist=None, fix=None,
            assist=None, synergy_mode="linear", synergy_params=None, drive_cap=None,
            passive_scale=None, synergy_axis="elevation", reserve="core", reserve_eps=0.01,
            passive_cost="quadratic", moment_arm_scale=None, effort_on="command", force_scaling=None):
    """Solve the seated model for one phase from each start; keep the lowest-cost
    solution that meets all constraints. Return predicted measures.

    rim_height (m): task-defined Drink (decision.md 13): the model gets a neck and the
    lips must lie on the glass rim (Posture.solve(rim_height=...)) instead of the
    measured wrist; the wrist position is then a prediction. Pick is unchanged (wrist
    target, head neutral: no neck). cocontraction / synergy: gains for impairment.cocontraction
    / impairment.synergy, applied as a coupling in the statics (decision.md 14). free_wrist: None = free with a wrist target, pinned at
    neutral for the sip (decision.md 13: freed, it goes to its range limits). hold_wrist: a wrist
    that is not free is held at neutral by its muscles (fixed coordinate, its equilibrium kept,
    as the head); False = locked, the lock carrying the wrist torque (decision.md 14). neck_deg:
    the head held at this angle for the sip (None: free). grip: {"friction": mu} -- the hand
    holds the glass in the power grasp (controller.grasp), its weight carried through friction at
    the contacts (mu: effective coefficient, safety margin included); None: the glass is a point
    mass on the hand and the fingers are pinned (decision.md 14). grip_wrist: gains for
    impairment.cocontraction.grip_wrist_matrix (finger flexors -> wrist extensors -> wrist flexors),
    chained after the elbow co-contraction. fix: {coordinate: degrees} held at these values
    (diagnostics, e.g. the measured shoulder elevation). assist: exoskeleton assistance law
    (bench.assist; Posture(assist=...)), None = none. synergy_mode / synergy_params: form of the
    synergy, Posture(synergy_mode=...): "linear" (default, the core model) or "saturating" (bench
    sensitivity mode). drive_cap: received drive <= 1 as a constraint of the inner problem
    (Posture(drive_cap=...), decision.md 15); None (default) = on wherever it is implemented
    (linear synergy, point-mass glass), off otherwise (saturating mode, grip: drive reported, not capped).

    synergy_axis, reserve, reserve_eps, passive_cost, moment_arm_scale, effort_on: review R3
    sensitivities, passed to Posture (decision.md 18); the defaults are the core model. force_scaling:
    None (core: peak forces not scaled) or "s2" (each muscle's active and passive peak force x s^2, s the
    scale of the segment its path ends on; scale_forces_s2).

    passive_scale: {muscle actuator: factor} on its passive force (biasprm[7], MuJoCo's fpmax;
    the active force does not use it); sensitivity analysis only (EXTENSIONS "triceps_passive_half",
    decision.md 15, 2026-12-17). None (default): MyoArm's own.

    Returned besides the best solution: pred["synergy_effort"] (the synergy trigger, abduction
    effort of the voluntary command at the solution; nan without a synergy), "synergy" (the
    saturating fixed point at the solution: K, effort, saturated, converged, iterations; None in
    linear mode), "per_start" (one dict per distinct start: x, cost, ok), "names" (the coordinates
    of x), "posture" (the Posture solved) and "u" (the voluntary command at the solution; the
    received drive is posture.drive(u, x))."""
    glass = glass_drink if phase == "drink" else 0.0
    rim = rim_height if phase == "drink" else None
    m = seated_model(task["s_upper"], task["s_fore"], glass_mass=0.0 if grip else glass, trunk_strength=trunk_strength,
                     neck=rim is not None)
    if force_scaling == "s2":                      # sensitivity (decision.md 18): peak force ~ s^2
        scale_forces_s2(m, task["s_upper"], task["s_fore"])
    elif force_scaling is not None:
        raise ValueError(f"unknown force_scaling {force_scaling!r}")
    for name, f in (passive_scale or {}).items():   # sensitivity: scaled passive muscle force
        i = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_ACTUATOR, name)
        if i < 0:
            raise KeyError(f"passive_scale: unknown actuator {name!r}")
        m.actuator_biasprm[i, 7] *= float(f)
    if weakness in ("mccrea", "dewald"):           # per-muscle active strength fitted on this model
        from myohemi.impairment.strength import apply_strength, fit_strength
        apply_strength(m, fit_strength(m, profile=weakness)[0])
    elif weakness == "uniform":                    # review R3 baseline (decision.md 18): every muscle x
        from myohemi.impairment.strength import DEWALD_RATIOS, apply_strength, _muscles   # Dewald's mean
        apply_strength(m, np.full(len(_muscles(m)), float(np.mean(list(DEWALD_RATIOS.values())))))
    elif isinstance(weakness, dict):               # review R3 prediction interval: Dewald's test, drawn ratios
        from myohemi.impairment.strength import apply_strength, fit_strength
        apply_strength(m, fit_strength(m, profile="dewald", override=weakness)[0])
    elif weakness is not None:
        raise ValueError(f"unknown weakness {weakness!r}")
    if free_wrist is None:
        free_wrist = rim is None
    if starts is None:
        starts = START_GRID if rim is None else SIP_START_GRID
    fixed = {"neck_flexion": np.radians(neck_deg)} if rim is not None and neck_deg is not None else {}
    if not free_wrist and hold_wrist:              # held at neutral: angle fixed, equilibrium kept
        free_wrist = True
        fixed.update({j: 0.0 for j in WRIST_JOINTS})
    fixed.update({k: np.radians(v) for k, v in (fix or {}).items()})
    fixed = fixed or None
    C = coupling_matrix_for(m, cocontraction)
    if grip_wrist:                                 # chained after co-contraction: (I + C_w)(I + C_cc)
        from myohemi.impairment.cocontraction import grip_wrist_matrix
        Cw = grip_wrist_matrix(m, grip_wrist)
        C = Cw if C is None else (np.eye(m.nu) + Cw) @ (np.eye(m.nu) + C) - np.eye(m.nu)
    grasp_kw = {}
    if grip:
        from myohemi.controller.grasp import load_grasp
        grasp_kw = dict(grasp=load_grasp(), glass_load=glass, friction=grip["friction"])
    P = Posture(m, w=w, free_wrist=free_wrist, weights=effort_weights(m, effort, trunk_factor),
                wrist_passive=wrist_passive, fixed=fixed, coupling=C, synergy=synergy, assist=assist,
                synergy_mode=synergy_mode, synergy_params=synergy_params,
                drive_cap=(synergy_mode == "linear" and not grip) if drive_cap is None else drive_cap,
                synergy_axis=synergy_axis, reserve=reserve, reserve_eps=reserve_eps, passive_cost=passive_cost,
                moment_arm_scale=moment_arm_scale, effort_on=effort_on, **grasp_kw)
    ph = task["phases"][phase]
    best = None
    seen = set()
    per_start = []
    for start in starts:
        x0 = np.clip(np.array([np.radians(start.get(n, 0.0)) for n in P.names]), P.lo, P.hi)
        if tuple(np.round(x0, 9)) in seen:              # starts that differ only in a held coordinate
            continue
        seen.add(tuple(np.round(x0, 9)))
        r = P.solve(ph["target"], x0, upright=(phase == "pick"), sagittal=(phase == "drink"), rim_height=rim)
        per_start.append(dict(x=r["x"], cost=r["cost"], ok=r["ok"]))
        if best is None or (r["ok"], -r["cost"]) > (best["ok"], -best["cost"]):
            best = r
    r = best
    sat = None
    if synergy_mode == "saturating":               # the fixed point (drive K) at the best solution,
        P.activations(r["x"])                      # used by muscle_activations below
        sat = dict(P.sat)
    P.set(r["x"])
    mujoco.mj_forward(m, P.d)
    ang, pos = trunk_measures(m, P.d)
    P.set(np.zeros(len(P.names)))
    mujoco.mj_forward(m, P.d)
    ang0, pos0 = trunk_measures(m, P.d)
    P.set(r["x"])
    mujoco.mj_kinematics(m, P.d)
    shoulder = P.d.xpos[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "humerus")]
    q = dict(zip(P.names, np.degrees(r["x"])))
    pred = {**{a: q[a] for a in ARM}, "wrist_flexion": q.get("flexion", 0.0), "wrist_deviation": q.get("deviation", 0.0),
            **{k: ang[k] - ang0[k] for k in ang}, "trunk_displacement_mm": 1000 * -(pos - pos0)[1],
            **_wrist_measures(1000 * (r["wrist"] - shoulder)), "neck_flexion": q.get("neck_flexion", 0.0),
            **muscle_activations(m, P, r["a"], r["x"]),
            **({"grip_force_N": float(r["contact_normal"].sum())} if grip else {})}
    pred["synergy_effort"] = P.synergy_effort(r["a"], r["x"])
    return dict(pred=pred, ok=r["ok"], cost=r["cost"], wrist_error_mm=r["wrist_error_mm"], x=r["x"], model=m,
                residual=r["equilibrium_residual"], message=str(r["message"]), n_starts=len(starts),
                synergy=sat, per_start=per_start, names=P.names, posture=P, u=r["a"])


# EMG channels (MHH) -> model muscles; the model value is the mean activation of the heads
# (MHH order, Averta et al. 2021 Table 3; abductor pollicis brevis and abductor digiti minimi
# have no counterpart in MyoArm, whose intrinsic hand muscles are lumped)
EMG_MUSCLES = {"deltoid_clavicular": ("DELT1",), "biceps": ("BIClong", "BICshort"),
               "triceps": ("TRIlong", "TRIlat", "TRImed"), "flexor_digitorum_superficialis": ("FDS2", "FDS3", "FDS4", "FDS5"),
               "extensor_digitorum": ("EDC2", "EDC3", "EDC4", "EDC5"), "brachioradialis": ("BRD",),
               "flexor_carpi_ulnaris": ("FCU",), "extensor_carpi_ulnaris": ("ECU",), "pronator_teres": ("PT",),
               "flexor_carpi_radialis": ("FCR",)}


def coupling_matrix_for(m, cocontraction=None, synergy=None):
    """(nu, nu) coupling C from co-contraction and synergy gains (None: no coupling)."""
    if not cocontraction and not synergy:
        return None
    C = np.zeros((m.nu, m.nu))
    if cocontraction:
        from myohemi.impairment.cocontraction import coupling_matrix
        C += coupling_matrix(m, cocontraction)
    if synergy:
        from myohemi.impairment.synergy import FlexorSynergy
        C += FlexorSynergy(m, synergy).C
    return C


def muscle_activations(m, P, u, x):
    """Activations received (drive) by the EMG-recorded muscles at posture x, mean over their heads."""
    a = dict(zip([mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, i) for i in P.act], P.drive(u, x)))
    return {f"a_{k}": float(np.mean([a[n] for n in names])) for k, names in EMG_MUSCLES.items()}


def _job(args):
    group, trial, w, glass, trunk_factor, weakness, rim_height, phases, *rest = args
    neck_deg = rest[0] if rest else NECK_CORE
    extra = rest[1] if len(rest) > 1 else {}             # e.g. cocontraction / synergy gains
    source = rest[2] if len(rest) > 2 else None          # data source (left arms, decision.md 17)
    task = trial_tasks(group, trial, source)
    rows = []
    for phase in phases:
        res = predict(task, phase, w, glass, trunk_factor=trunk_factor, weakness=weakness, rim_height=rim_height,
                      neck_deg=neck_deg, **extra)
        meas = task["phases"][phase]["measured"]
        row = dict(group=group, subject=trial.split("_")[0], trial=trial, phase=phase, w=w, glass_drink=glass,
                   trunk_factor=trunk_factor, weakness=weakness or "none",
                   rim_height_mm=np.nan if rim_height is None else 1000 * rim_height,
                   neck_deg=np.nan if neck_deg is None else neck_deg,
                   **{f"k_{a}_{b}": v for (a, b), v in (extra.get("cocontraction") or {}).items()},
                   **{f"syn_{t}": v for t, v in (extra.get("synergy") or {}).items()},
                   **{f"gw_{t}": v for t, v in (extra.get("grip_wrist") or {}).items()},
                   **({"friction": extra["grip"]["friction"]} if extra.get("grip") else {}),
                   ok=res["ok"], cost=res["cost"], wrist_error_mm=res["wrist_error_mm"], residual=res["residual"])
        for k, v in res["pred"].items():
            row["pred_" + k] = v
        for k, v in meas.items():
            row["meas_" + k] = v
        rows.append(row)
    return rows


_LIMITS = None


def _one_thread():
    """Worker initialiser: one BLAS/OpenMP thread per process. Without it each worker
    used ~16 threads, and 14 workers on 16 cores ran at load ~130 (20x slower)."""
    global _LIMITS
    from threadpoolctl import threadpool_limits
    _LIMITS = threadpool_limits(1)


def cohort_trials(group, first_only=False):
    trials = sorted(os.path.basename(p)[:-4] for g, folder, p in list_trials()
                    if g == group and in_cohort(folder, p))
    if first_only:                                 # one trial per subject (the first)
        trials = [t for i, t in enumerate(trials) if i == 0 or t.split("_")[0] != trials[i - 1].split("_")[0]]
    return trials


def run(group="healthy", w=1.0, glass=0.25, jobs=None, subjects=None, trunk_factor=1.0, first_only=False,
        out_name=None, weakness=None, rim_height=None, phases=tuple(PHASES)):
    trials = cohort_trials(group, first_only)
    if subjects:
        trials = [t for t in trials if t.split("_")[0] in subjects]
    args = [(group, t, w, glass, trunk_factor, weakness, rim_height, tuple(phases)) for t in trials]
    with ProcessPoolExecutor(max_workers=jobs or os.cpu_count(), initializer=_one_thread) as ex:
        rows = [r for rs in ex.map(_job, args) for r in rs]
    T = pd.DataFrame(rows)
    out = os.path.join(get_path("output_dir"), "posture")
    os.makedirs(out, exist_ok=True)
    name = out_name or f"{group}_w{w:g}_tf{trunk_factor:g}_glass{glass:g}.csv"
    os.makedirs(os.path.dirname(os.path.join(out, name)), exist_ok=True)
    T.drop(columns=[c for c in ("model", "x") if c in T]).round(4).to_csv(os.path.join(out, name), index=False)
    return T


def run_sip(jobs=None, out_name=None, rim_height=RIM_HEIGHT_FROZEN, neck_deg=NECK_SIP_DEG):
    """Task-defined Drink with the frozen controller and rim height: all healthy trials, and the
    stroke trials without deficits and with McCrea weakness (decision.md 13)."""
    configs = [("healthy", None), ("stroke", None), ("stroke", "mccrea")]
    out_name = out_name or f"sip_frozen_rim{1000 * rim_height:g}_neck{'free' if neck_deg is None else f'{neck_deg:g}'}.csv"
    args = [(g, t, W_FROZEN, 0.25, TRUNK_FACTOR_FROZEN, wk, rim_height, ("drink",), neck_deg)
            for g, wk in configs for t in cohort_trials(g)]
    with ProcessPoolExecutor(max_workers=jobs or os.cpu_count(), initializer=_one_thread) as ex:
        rows = [r for rs in ex.map(_job, args) for r in rs]
    T = pd.DataFrame(rows)
    T.round(4).to_csv(os.path.join(get_path("output_dir"), "posture", out_name), index=False)
    return T


def run_full(jobs=None, out_name="full_model.csv", phases=("pick", "drink"), extensions=()):
    """Healthy model (normal coupling) on all healthy trials; stroke model (weakness + stroke
    coupling) on all stroke trials; plus the stroke trials with the healthy model as the
    no-deficit reference (decision.md 14). extensions: names in EXTENSIONS (e.g. ("grip",)),
    added to every configuration."""
    configs = [("healthy", None, deficits("healthy", extensions)), ("stroke", None, deficits("healthy", extensions)),
               ("stroke", WEAKNESS_PROFILE, deficits("stroke", extensions))]
    args = [(g, t, W_FROZEN, 0.25, TRUNK_FACTOR_FROZEN, wk, RIM_HEIGHT_FROZEN, tuple(phases), NECK_CORE, extra)
            for g, wk, extra in configs for t in cohort_trials(g)]
    with ProcessPoolExecutor(max_workers=jobs or os.cpu_count(), initializer=_one_thread) as ex:
        rows = [r for rs in ex.map(_job, args) for r in rs]
    T = pd.DataFrame(rows)
    T.round(5).to_csv(os.path.join(get_path("output_dir"), "posture", out_name), index=False)
    return T


def main(argv=None):
    ap = argparse.ArgumentParser(description="Predict drinking postures and compare with the IK")
    ap.add_argument("--group", default="healthy")
    ap.add_argument("--w", type=float, default=1.0)
    ap.add_argument("--glass", type=float, default=0.25)
    ap.add_argument("--subjects", nargs="*")
    ap.add_argument("--jobs", type=int)
    ap.add_argument("--trunk-factor", type=float, default=1.0)
    ap.add_argument("--first-only", action="store_true", help="one trial per subject")
    a = ap.parse_args(argv)
    T = run(a.group, a.w, a.glass, a.jobs, a.subjects, a.trunk_factor, a.first_only)
    print(T.groupby("phase")[["ok", "wrist_error_mm"]].agg(["mean", "max"]))


if __name__ == "__main__":
    main()
