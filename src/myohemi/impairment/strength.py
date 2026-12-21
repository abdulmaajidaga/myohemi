"""
Per-muscle weakness fitted to measured paretic strength (decision.md 12).

The paretic/healthy ratio of maximal isometric torque in 8 shoulder and elbow
actions (McCrea, Eng & Hodgson 2003, Fig. 3, digitised; notes/literature_values.csv)
is reproduced by per-muscle factors f_i on the **active** peak force (MuJoCo
``gainprm[2]``; passive ``biasprm`` unchanged): reduced drive, with activation still
0-1 of the patient's own, reduced maximum.

At each action's test posture, the model's maximal torque is the sum over muscles
pushing that way at full activation: tau_k(f) = sum_i p_ik f_i, with p_ik = action
moment arm x active force (incl. force-length) at that posture, so each measured
ratio is one linear equation. 63 muscles, 8 equations: the solution closest to the
mean ratio is taken (bounded least squares); muscles not tested by McCrea (wrist,
hand) stay near that mean.

Test postures, read from McCrea's Fig. 1 (interpretations recorded in decision.md):
elbow: arm forward horizontal, elbow 60 deg ("120 deg" read as the included
angle); shoulder flexion/extension: 45 deg flexion, elbow 90; abduction/adduction:
35 deg in the frontal plane, elbow 90; rotation: 45 deg flexion + 15 deg abduction
(elevation ~47, plane ~75), 45 deg internal rotation, elbow 90.
"""
from __future__ import annotations

import mujoco
import numpy as np
from scipy.optimize import lsq_linear

from myohemi.impairment.weakness import actions

# McCrea et al. 2003, Fig. 3: paretic / healthy non-dominant peak torque (digitised)
MCCREA_RATIOS = {
    "elbow_extension": 0.223 / 0.403, "elbow_flexion": 0.280 / 0.546,
    "shoulder_flexion": 0.248 / 0.504, "shoulder_extension": 0.196 / 0.464,
    "shoulder_abduction": 0.174 / 0.393, "shoulder_adduction": 0.171 / 0.467,
    "shoulder_internal_rotation": 0.147 / 0.250, "shoulder_external_rotation": 0.097 / 0.228,
}
# action -> (key in weakness.actions output, sign, test posture in deg)
_ACTIONS = {
    "elbow_flexion": ("elbow_flexion", +1, {"elv_angle": 90, "shoulder_elv": 90, "elbow_flexion": 60}),
    "elbow_extension": ("elbow_flexion", -1, {"elv_angle": 90, "shoulder_elv": 90, "elbow_flexion": 60}),
    "shoulder_flexion": ("flex", +1, {"elv_angle": 90, "shoulder_elv": 45, "elbow_flexion": 90}),
    "shoulder_extension": ("flex", -1, {"elv_angle": 90, "shoulder_elv": 45, "elbow_flexion": 90}),
    "shoulder_abduction": ("abd", +1, {"elv_angle": 0, "shoulder_elv": 35, "elbow_flexion": 90}),
    "shoulder_adduction": ("abd", -1, {"elv_angle": 0, "shoulder_elv": 35, "elbow_flexion": 90}),
    "shoulder_internal_rotation": ("introt", +1, {"elv_angle": 75, "shoulder_elv": 47, "shoulder_rot": 45, "elbow_flexion": 90}),
    "shoulder_external_rotation": ("introt", -1, {"elv_angle": 75, "shoulder_elv": 47, "shoulder_rot": 45, "elbow_flexion": 90}),
}


# Dewald & Beer 2001 (Muscle Nerve 24:273), Table 2, sex-pooled means: paretic / NON-PARETIC
# maximal isometric torque, the same 8 patients (FMA 17-56/66) whose flexor synergy anchors the
# synergy gains (decision.md 14: one cohort for both deficits). Reference = the non-paretic arm
# (itself ~15% weaker than healthy, McCrea 2003): not corrected.
DEWALD_RATIOS = {
    "elbow_flexion": 0.47, "elbow_extension": 0.33, "shoulder_flexion": 0.75, "shoulder_extension": 0.47,
    "shoulder_abduction": 0.63, "shoulder_adduction": 0.44, "shoulder_external_rotation": 0.39,
    "shoulder_internal_rotation": 0.59,
}
# All actions tested at one posture: 80 deg shoulder abduction, 0 deg flexion (upper arm in the
# coronal plane: MyoArm elv_angle 0), elbow 90 deg, forearm neutral (Dewald & Beer 2001, Methods).
_DEWALD_POSE = {"elv_angle": 0, "shoulder_elv": 80, "elbow_flexion": 90}
# With the arm abducted 80 deg, the thorax's side-to-side axis lies almost along the humerus, so
# "flexion" about it degenerates into humeral rotation (infraspinatus came out as the main flexor).
# Shoulder flexion/extension here = horizontal flexion (abducted arm moved forward), about the
# vertical axis: our interpretation of Dewald's DOF (axes not stated in the paper; decision.md 14).
_DEWALD_ACTIONS = {name: ("hflex" if key == "flex" else key, sign, _DEWALD_POSE)
                   for name, (key, sign, _) in _ACTIONS.items()}
PROFILES = {"mccrea": (MCCREA_RATIOS, _ACTIONS), "dewald": (DEWALD_RATIOS, _DEWALD_ACTIONS)}


def _muscles(m):
    return np.where(m.actuator_dyntype == mujoco.mjtDyn.mjDYN_MUSCLE)[0]


def _active_force(m, pose):
    """Active force at full activation (N) of every actuator at `pose` (qpos0 elsewhere)."""
    d = mujoco.MjData(m)
    d.qpos[:] = m.qpos0
    for j in range(m.njnt):
        n = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, j)
        base = n[:-2] if n.endswith(("_r", "_l")) else n
        if base in pose:
            d.qpos[m.jnt_qposadr[j]] = np.radians(pose[base])
    F = []
    for a in (0.0, 1.0):
        d.act[:] = a
        mujoco.mj_forward(m, d)
        F.append(-d.actuator_force.copy())          # tension positive
    return F[1] - F[0]


def capacity_matrix(m, test_actions=None):
    """{action: p (n_muscles,)}: torque contribution per unit strength factor at the test posture."""
    mus = _muscles(m)
    P = {}
    for name, (key, sign, pose) in (test_actions or _ACTIONS).items():
        A = actions(m, [pose])[key][mus]
        P[name] = np.maximum(0.0, sign * A) * _active_force(m, pose)[mus]
    return P


def fit_strength(m, ratios=MCCREA_RATIOS, weight=1e3, bounds=(0.0, 1.0), profile=None, override=None):
    """Per-muscle factors on active peak force reproducing `ratios` (or a named `profile`:
    "mccrea", "dewald"; its ratios and test postures). Returns (f, achieved ratios).
    override: {action: ratio} replacing the profile's ratios at its test postures (review R3 prediction
    interval, decision.md 18); None = the profile's own."""
    test_actions = None
    if profile is not None:
        ratios, test_actions = PROFILES[profile]
    if override is not None:
        ratios = {k: float(override[k]) for k in ratios}
    P = capacity_matrix(m, test_actions)
    mean = float(np.mean(list(ratios.values())))
    rows, rhs = [], []
    for name, r in ratios.items():
        p = P[name] / P[name].sum()                 # ratio error as the residual
        rows.append(weight * p)
        rhs.append(weight * r)
    n = len(_muscles(m))
    A = np.vstack(rows + [np.eye(n)])
    b = np.r_[rhs, np.full(n, mean)]
    f = lsq_linear(A, b, bounds=bounds).x
    achieved = {name: float(P[name] @ f / P[name].sum()) for name in ratios}
    return f, achieved


def apply_strength(m, f):
    """Scale the active peak force of the model's muscles in place (passive force unchanged)."""
    mus = _muscles(m)
    m.actuator_gainprm[mus, 2] *= np.asarray(f, float)
    return m
