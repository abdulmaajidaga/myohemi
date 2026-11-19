"""
Stage 4 — inverse kinematics on MyoSuite's MyoArm, per subject.

    python -m myohemi.kinematics.ik                  # all included subjects -> output/ik4/
    python -m myohemi.kinematics.ik --subjects S5 03

Model: myohemi.models.myoarm.ik_spec (myo_sim MyoArm + trunk on a movable base).
Solved per frame: 11 independent coordinates --
    root_tx/ty/tz, trunk_axial_rotation, trunk_lateral_lean, trunk_forward_lean,
    elv_angle, shoulder_elv, shoulder_rot, elbow_flexion, pro_sup.
Shoulder girdle: MyoArm's joint-equality constraints (scapulohumeral rhythm)
are enforced exactly except the two sternoclavicular ones, which are solved as
free coordinates (see Tracking). Wrist flexion/deviation and the 20 finger DOFs are pinned at
0 (no marker on the hand).

Per subject (included right-arm trials only):
1. Names: acromion and forearm-cluster markers assigned by position
   (preprocess.assign_acromion_by_position / assign_forearm_by_position).
2. Scaling: upper arm and forearm scaled separately so that the model's
   GH -> lateral-epicondyle and lateral-epicondyle -> styloid-midpoint lengths
   (MyoArm's own marker sites) equal the subject's GH -> ELB_L and
   ELB_L -> WRA/WRB-midpoint (GH from pooled SCoRE). ELB_M is not used anywhere
   in the IK. Bodies
   and sites on each segment scale uniformly; meshes and muscle paths are not
   touched (kinematics only).
3. Calibration, at rest (frames before the labelled Pick):
   a. pose the model from anatomical landmarks only -- GH, ELB_L, ELB_M
      (where captured), WRA, WRB against MyoArm's own anatomical marker sites --
      with trunk lean = 0 (trunk angles are relative to rest: absolute trunk
      posture is not measurable without thorax landmarks) and heading from the
      chest plate;
   b. place every marker's site where it sits on its body in that pose
      (median over rest frames of the subject's trials).
4. Tracking (defaults chosen 2026-11-18, see notes/decision.md):
   per frame, the trunk/base coordinates are solved from the four chest-plate
   markers alone; then the arm (all other markers except ELB_M) with the trunk
   held. Bounded nonlinear least squares (scipy TRF), equal weights, analytic
   MuJoCo Jacobians, warm start; no damping, restarts or thresholds.
   The two sternoclavicular joints are free of MyoArm's shoulder rhythm (the
   other 9 couplings are enforced): with the rhythm fixed and one global fit,
   shoulder-girdle motion was absorbed as fake trunk lean (trunk vs plate
   r = 0.10). --no-trunk-from-plate --no-free-girdle restores the global fit
   with MyoSuite's full rhythm.

Joint limits: MyoSuite's, except elbow flexion relaxed to 150 deg (measured
model-free flexion exceeds 130 deg in 29/75 trials; analysis/elbow_limit_check).
"""
import argparse
import functools
import json
import os
from collections import defaultdict

import mujoco
import numpy as np
import pandas as pd
from scipy.optimize import least_squares

from myohemi.data.audit import list_trials, in_cohort, read_raw
from myohemi.data.preprocess import assign_acromion_by_position, assign_forearm_by_position
from myohemi.kinematics.landmark_angles import subject_gh, heading_frame
from myohemi.models.myoarm import ik_spec
from myohemi.utils.config import get_path

ELBOW_MAX_DEG = 150.0

INDEPENDENT = ["root_tx", "root_ty", "root_tz", "trunk_axial_rotation",
               "trunk_lateral_lean", "trunk_forward_lean",
               "elv_angle", "shoulder_elv", "shoulder_rot", "elbow_flexion", "pro_sup"]
PINNED = ["deviation", "flexion",
          "cmc_abduction", "cmc_flexion", "mp_flexion", "ip_flexion",
          "mcp2_flexion", "mcp2_abduction", "pm2_flexion", "md2_flexion",
          "mcp3_flexion", "mcp3_abduction", "pm3_flexion", "md3_flexion",
          "mcp4_flexion", "mcp4_abduction", "pm4_flexion", "md4_flexion",
          "mcp5_flexion", "mcp5_abduction", "pm5_flexion", "md5_flexion"]

MARKER_BODY = {
    "CS_1": "chest", "CS_2": "chest", "CS_3": "chest", "CS_4": "chest",
    "SA_1": "scapula", "SA_2": "scapula", "SA_3": "scapula",
    "H_1": "humerus", "H_2": "humerus", "H_3": "humerus",
    "H_4": "humerus", "H_5": "humerus", "H_6": "humerus",
    "ELB_L": "humerus", "ELB_M": "humerus",
    "RU_1": "radius", "RU_2": "radius", "RU_3": "radius", "RU_4": "radius",
    "WRA": "radius", "WRB": "ulna",
}
# MyoArm's own anatomical marker sites (myo_sim names; same bodies and positions as
# the legacy R.Elbow.Lateral_marker etc., checked 2026-11-19)
ANATOMICAL = {"ELB_L": "Elbow_Lateral_marker_r", "ELB_M": "Elbow_Medial_marker_r",
              "WRA": "Radius_marker_r", "WRB": "Ulna_marker_r"}
TRACKED = [m for m in MARKER_BODY if m != "ELB_M"]
UPPER_ARM_BODIES = {"humerus"}
FOREARM_BODIES = {"ulna", "radius"}


# ---------------------------------------------------------------- model
def build_model(s_upper=1.0, s_fore=1.0, sites=None):
    """Compile the IK model with segment scaling, extra sites and the elbow limit.

    sites: {name: (body, local_pos_m)} added as sites (positions are final,
    i.e. already in the scaled body's frame).
    """
    spec = ik_spec()
    spec.joint("elbow_flexion").range = [0.0, np.radians(ELBOW_MAX_DEG)]
    spec.body("ulna").pos = np.asarray(spec.body("ulna").pos) * s_upper
    spec.body("radius").pos = np.asarray(spec.body("radius").pos) * s_fore
    spec.body("lunate").pos = np.asarray(spec.body("lunate").pos) * s_fore
    # Each segment is scaled uniformly (a similarity about its body origin), so
    # everything on it scales by the same factor: sites (markers, muscle path
    # points, wrap sidesites), wrap surfaces and collision shapes (position and
    # size), and the bone meshes. Without the geoms, muscles wrapping near the
    # elbow kept the default wrap positions (e.g. brachioradialis at s = 1.17 had
    # 0.39x instead of 1.17x its elbow lever arm at 90 deg). Decision 2026-11-19.
    factor = lambda body: s_upper if body in UPPER_ARM_BODIES else s_fore if body in FOREARM_BODIES else None
    for s in spec.sites:
        f = factor(s.parent.name)
        if f is not None:
            s.pos = np.asarray(s.pos) * f
    for g in spec.geoms:
        f = factor(g.parent.name)
        if f is None:
            continue
        g.pos = np.asarray(g.pos) * f
        if not np.isnan(g.fromto[0]):
            g.fromto = np.asarray(g.fromto) * f
        if g.type == mujoco.mjtGeom.mjGEOM_MESH:
            mesh = spec.mesh(g.meshname)
            mesh.scale = np.asarray(mesh.scale) * f
        else:
            g.size = np.asarray(g.size) * f
    gh = spec.body("humerus").add_site()
    gh.name = "GH_centre"
    for name, (body, pos) in (sites or {}).items():
        s = spec.body(body).add_site()
        s.name = "mk_" + name
        s.pos = np.asarray(pos, float)
    m = spec.compile()
    if s_upper != 1.0 or s_fore != 1.0:
        # Muscle length ranges follow the scaling (OpenSim scale-tool rule): each
        # muscle's declared range, from which MuJoCo derives its optimal fibre and
        # tendon lengths, is multiplied by that muscle's length ratio scaled/default
        # at the default pose (qpos0). A muscle lying within the scaled segments then
        # keeps exactly its force-length behaviour (tested); unscaled muscles are
        # untouched. Decision 2026-11-19.
        m.actuator_lengthrange[:] *= (_default_pose_lengths(m) / _unscaled_default_lengths())[:, None]
    return m


def _default_pose_lengths(m):
    d = mujoco.MjData(m)
    d.qpos[:] = m.qpos0
    mujoco.mj_forward(m, d)
    return d.actuator_length.copy()


@functools.lru_cache(maxsize=1)
def _unscaled_default_lengths():
    return _default_pose_lengths(ik_spec().compile())


FREE_GIRDLE_JOINTS = ["sternoclavicular_r2", "sternoclavicular_r3"]


class Kin:
    """Independent-coordinate kinematics with MyoArm's joint couplings enforced.

    free_girdle=True (the default used by calibrate/run): the two sternoclavicular
    joints are released from their couplings to shoulder_elv and solved as
    independent coordinates (appended after INDEPENDENT); the other 9 couplings stay.
    """

    def __init__(self, m, free_girdle=False):
        self.m, self.d = m, mujoco.MjData(m)
        jid = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, n)
        self.names = INDEPENDENT + (FREE_GIRDLE_JOINTS if free_girdle else [])
        self.ind = [jid(n) for n in self.names]
        self.pinned = [jid(n) for n in PINNED if jid(n) >= 0]
        self.coupled = []                 # (obj1 joint, obj2 joint, polycoef)
        for i in range(m.neq):
            if m.eq_type[i] == mujoco.mjtEq.mjEQ_JOINT and m.eq_active0[i] \
                    and m.eq_obj1id[i] not in self.ind:
                self.coupled.append((m.eq_obj1id[i], m.eq_obj2id[i], m.eq_data[i][:5].copy()))
        self.lo = np.array([m.jnt_range[j][0] for j in self.ind])
        self.hi = np.array([m.jnt_range[j][1] for j in self.ind])
        self.qadr = np.array([m.jnt_qposadr[j] for j in self.ind])
        self.dadr = np.array([m.jnt_dofadr[j] for j in self.ind])

    def set(self, x):
        m, d = self.m, self.d
        d.qpos[:] = m.qpos0
        d.qpos[self.qadr] = x
        for j in self.pinned:
            d.qpos[m.jnt_qposadr[j]] = 0.0
        for j1, j2, c in self.coupled:
            q2 = d.qpos[m.jnt_qposadr[j2]] - m.qpos0[m.jnt_qposadr[j2]]
            d.qpos[m.jnt_qposadr[j1]] = m.qpos0[m.jnt_qposadr[j1]] + np.polyval(c[::-1], q2)
        mujoco.mj_kinematics(m, d)
        mujoco.mj_comPos(m, d)

    def dq_dx(self, x):
        """(nv, n_ind) map from independent coordinates to all DOF velocities."""
        m = self.m
        A = np.zeros((m.nv, len(self.ind)))
        for k, da in enumerate(self.dadr):
            A[da, k] = 1.0
        col = {j: k for k, j in enumerate(self.ind)}
        for j1, j2, c in self.coupled:
            if j2 in col:
                q2 = x[col[j2]]
                deriv = sum(i * c[i] * q2 ** (i - 1) for i in range(1, 5))
                A[m.jnt_dofadr[j1], col[j2]] = deriv
        return A

    def site_pos(self, sids):
        return self.d.site_xpos[sids].copy()

    def site_jac(self, sids, x):
        A = self.dq_dx(x)
        J = np.zeros((3 * len(sids), self.m.nv))
        for i, s in enumerate(sids):
            mujoco.mj_jacSite(self.m, self.d, J[3 * i:3 * i + 3], None, s)
        return J @ A


def solve_frame(kin, sids, targets_m, x0, fixed=None):
    """Bounded least squares for one frame. targets_m: (k,3) metres (NaN rows skipped)."""
    ok = ~np.isnan(targets_m).any(axis=1)
    sids, tgt = np.asarray(sids)[ok], targets_m[ok]
    free = np.ones(len(x0), bool)
    if fixed:
        for k in fixed:
            free[k] = False
    xf = x0.copy()

    def full(z):
        x = xf.copy()
        x[free] = z
        return x

    def res(z):
        kin.set(full(z))
        return (kin.site_pos(sids) - tgt).ravel()

    def jac(z):
        x = full(z)
        kin.set(x)
        return kin.site_jac(sids, x)[:, free]

    lo, hi = kin.lo[free], kin.hi[free]
    z0 = np.clip(x0[free], lo + 1e-9, hi - 1e-9)
    r = least_squares(res, z0, jac=jac, bounds=(lo, hi), method="trf", x_scale="jac")
    x = full(r.x)
    kin.set(x)
    return x, r


# ---------------------------------------------------------------- subject pipeline
def _phase():
    ph = {}
    for g in ("healthy", "stroke"):
        with open(get_path(f"phase_indices_{g}")) as f:
            ph.update(json.load(f))
    return ph


def load_subject(paths):
    trials = {}
    for p in paths:
        M = read_raw(p)
        assign_acromion_by_position(M)
        assign_forearm_by_position(M)
        trials[os.path.splitext(os.path.basename(p))[0]] = M
    return trials


def segment_lengths(trials, ghs):
    """Subject's GH -> ELB_L and ELB_L -> wrist-centre lengths (m), all frames.

    Uses the lateral epicondyle marker, not the epicondyle midpoint, so the IK
    never needs ELB_M (S12_12_1 sees it in 3 frames). Compared like-for-like with
    MyoArm's own lateral-epicondyle and styloid marker sites (model_lengths).
    Versus the earlier midpoint-based scaling: within 3.2% (upper arm) and 2.0%
    (forearm) median over subjects.
    """
    up = np.concatenate([np.linalg.norm(M["ELB_L"] - gh, axis=1) for M, gh in zip(trials.values(), ghs)])
    fo = np.concatenate([np.linalg.norm(0.5 * (M["WRA"] + M["WRB"]) - M["ELB_L"], axis=1) for M in trials.values()])
    return float(np.nanmedian(up)) / 1000.0, float(np.nanmedian(fo)) / 1000.0


def model_lengths(m):
    """Model's GH -> lateral-epicondyle site and lateral-epicondyle -> styloid-midpoint (m), default pose."""
    d = mujoco.MjData(m)
    mujoco.mj_kinematics(m, d)
    s = lambda n: d.site_xpos[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SITE, n)]
    el = s(ANATOMICAL["ELB_L"])
    wr = 0.5 * (s(ANATOMICAL["WRA"]) + s(ANATOMICAL["WRB"]))
    return float(np.linalg.norm(el - s("GH_centre"))), float(np.linalg.norm(wr - el))


def calibrate(trials, ghs, rest_masks, step=5, free_girdle=True):
    """Scale the model and place marker sites for one subject. Returns (model, kin, info)."""
    m0 = build_model()
    mu, mf = model_lengths(m0)
    su_d, sf_d = segment_lengths(trials, ghs)
    s_upper, s_fore = su_d / mu, sf_d / mf
    m1 = build_model(s_upper, s_fore)
    kin = Kin(m1)
    sid = lambda n: mujoco.mj_name2id(m1, mujoco.mjtObj.mjOBJ_SITE, n)
    anat_sites = [sid("GH_centre")] + [sid(ANATOMICAL[k]) for k in ("ELB_L", "ELB_M", "WRA", "WRB")]
    ax = INDEPENDENT.index("trunk_axial_rotation")
    lat, fwd = INDEPENDENT.index("trunk_lateral_lean"), INDEPENDENT.index("trunk_forward_lean")
    thorax = mujoco.mj_name2id(m1, mujoco.mjtObj.mjOBJ_BODY, "chest")       # rigid upper trunk
    local = defaultdict(list)
    anat_res = []
    for (t, M), gh, rest in zip(trials.items(), ghs, rest_masks):
        H = heading_frame(M, rest)                       # columns: anterior, up, right
        kin.set(np.zeros(len(INDEPENDENT)))
        model_ant = kin.d.xmat[thorax].reshape(3, 3)[:, 0]
        yaw = np.arctan2(H[1, 0], H[0, 0]) - np.arctan2(model_ant[1], model_ant[0])
        x = np.zeros(len(INDEPENDENT))
        x[ax] = (yaw + np.pi) % (2 * np.pi) - np.pi
        frames = np.where(rest)[0][::step]
        # initial base translation: put the model GH on the measured GH
        kin.set(x)
        x[:3] += gh[frames[0]] / 1000.0 - kin.d.site_xpos[anat_sites[0]]
        for f in frames:
            tg = np.vstack([gh[f], M["ELB_L"][f], M["ELB_M"][f], M["WRA"][f], M["WRB"][f]]) / 1000.0
            x, r = solve_frame(kin, anat_sites, tg, x, fixed=[ax, lat, fwd])
            anat_res.append(np.sqrt(np.mean(r.fun.reshape(-1, 3) ** 2, axis=0).sum()) * 1000)
            for mk, body in MARKER_BODY.items():
                p = M[mk][f]
                if np.isnan(p).any():
                    continue
                b = mujoco.mj_name2id(m1, mujoco.mjtObj.mjOBJ_BODY, body)
                R, o = kin.d.xmat[b].reshape(3, 3), kin.d.xpos[b]
                local[mk].append(R.T @ (p / 1000.0 - o))
    sites = {mk: (MARKER_BODY[mk], np.median(local[mk], axis=0)) for mk in MARKER_BODY if local[mk]}
    m2 = build_model(s_upper, s_fore, sites)
    info = {"s_upper": s_upper, "s_fore": s_fore, "upper_m": su_d, "forearm_m": sf_d,
            "calib_anat_rms_mm": float(np.median(anat_res)),
            "site_spread_mm": {mk: float(np.median(np.linalg.norm(np.array(v) - np.median(v, axis=0), axis=1)) * 1000)
                               for mk, v in local.items() if len(v)}}
    return m2, Kin(m2, free_girdle), info


TRUNK_COORDS = ["root_tx", "root_ty", "root_tz", "trunk_axial_rotation",
                "trunk_lateral_lean", "trunk_forward_lean"]
THORAX_MARKERS = ["CS_1", "CS_2", "CS_3", "CS_4"]


def track(kin, M, rest, x_rest, trunk_from_plate=True):
    """Solve every frame of one trial. Returns (angles DataFrame, residual (n, k) mm).

    trunk_from_plate: solve the trunk/base coordinates from the chest-plate
    markers alone, then the arm (all other markers) with the trunk held -- each
    segment's pose from its own markers. Otherwise one global fit of all markers.
    """
    m = kin.m
    site = lambda mk: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SITE, "mk_" + mk)
    sids = [site(mk) for mk in TRACKED]
    X = np.stack([M[mk] for mk in TRACKED], axis=1) / 1000.0
    n = len(X)
    out = np.zeros((n, len(kin.names)))
    res = np.full((n, len(TRACKED)), np.nan)
    trunk_idx = [kin.names.index(c) for c in TRUNK_COORDS]
    arm_idx = [i for i in range(len(kin.names)) if i not in trunk_idx]
    cs = [TRACKED.index(mk) for mk in THORAX_MARKERS]
    rest_idx = [i for i in range(len(TRACKED)) if i not in cs]
    x = x_rest.copy()
    for f in range(n):
        if trunk_from_plate:
            x, _ = solve_frame(kin, [sids[i] for i in cs], X[f][cs], x, fixed=arm_idx)
            x, _ = solve_frame(kin, [sids[i] for i in rest_idx], X[f][rest_idx], x, fixed=trunk_idx)
            kin.set(x)
            fit = kin.site_pos(sids)
            r_all = (fit - X[f])
        else:
            x, r = solve_frame(kin, sids, X[f], x)
            r_all = np.full((len(TRACKED), 3), np.nan)
            r_all[~np.isnan(X[f]).any(axis=1)] = r.fun.reshape(-1, 3)
        out[f] = x
        res[f] = np.linalg.norm(r_all, axis=1) * 1000
    deg = [c for c in kin.names if not c.startswith("root_t")]
    A = pd.DataFrame(out, columns=kin.names)
    A[deg] = np.degrees(A[deg])
    A[["root_tx", "root_ty", "root_tz"]] *= 1000.0
    return A, res


def rest_pose(kin, M, rest):
    """Solve the first rest frame from all tracked markers, starting from a pose that
    puts GH and heading right; this is the tracking start."""
    m = kin.m
    sids = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SITE, "mk_" + mk) for mk in TRACKED]
    H = heading_frame(M, rest)
    thorax = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "chest")        # rigid upper trunk
    kin.set(np.zeros(len(kin.names)))
    ant = kin.d.xmat[thorax].reshape(3, 3)[:, 0]
    x = np.zeros(len(kin.names))
    x[kin.names.index("trunk_axial_rotation")] = ((np.arctan2(H[1, 0], H[0, 0]) - np.arctan2(ant[1], ant[0]) + np.pi) % (2 * np.pi)) - np.pi
    kin.set(x)
    cs = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SITE, f"mk_CS_{i}") for i in (1, 2, 3, 4)]
    x[:3] += np.mean([M[f"CS_{i}"][0] for i in (1, 2, 3, 4)], axis=0) / 1000.0 - kin.d.site_xpos[cs].mean(axis=0)
    X0 = np.stack([M[mk][0] for mk in TRACKED]) / 1000.0
    x, _ = solve_frame(kin, sids, X0, x)
    return x


def run(out_dir, subjects=None, free_girdle=True, trunk_from_plate=True):
    ph = _phase()
    by = defaultdict(list)
    for g, folder, p in list_trials():
        if in_cohort(folder, p):
            by[(g, os.path.basename(p).split("_")[0])].append(p)
    rows = []
    for (g, s), paths in sorted(by.items()):
        if subjects and s not in subjects:
            continue
        trials = load_subject(sorted(paths))
        rests = []
        for t, M in trials.items():
            rest = np.zeros(len(M["WRA"]), bool)
            rest[:ph[t + ".csv"][0]] = True
            rests.append(rest)
        try:
            ghs, _ = subject_gh(list(trials.values()))
            model, kin, info = calibrate(trials, ghs, rests, free_girdle=free_girdle)
        except ValueError as e:                      # data limits only (e.g. ELB_M never captured)
            rows.append(dict(group=g, subject=s, status=f"skipped: {e}"))
            continue
        for (t, M), rest in zip(trials.items(), rests):
            x0 = rest_pose(kin, M, rest)
            A, res = track(kin, M, rest, x0, trunk_from_plate=trunk_from_plate)
            d = os.path.join(out_dir, g)
            os.makedirs(d, exist_ok=True)
            A.round(4).to_csv(os.path.join(d, t + ".csv"), index_label="frame")
            row = dict(group=g, subject=s, trial=t, status="ok", frames=len(A),
                       s_upper=round(info["s_upper"], 4), s_fore=round(info["s_fore"], 4),
                       calib_anat_rms_mm=round(info["calib_anat_rms_mm"], 1),
                       rms_all_mm=round(float(np.sqrt(np.nanmean(res ** 2))), 2),
                       elbow_at_limit_pct=round(float((A.elbow_flexion > ELBOW_MAX_DEG - 0.05).mean() * 100), 1))
            for i, mk in enumerate(TRACKED):
                row[f"{mk}_mm"] = round(float(np.nanmedian(res[:, i])), 2)
            rows.append(row)
            print(f"{t:9s} rms {row['rms_all_mm']:6.2f} mm  (s_upper {info['s_upper']:.3f}, s_fore {info['s_fore']:.3f})", flush=True)
    R = pd.DataFrame(rows)
    os.makedirs(out_dir, exist_ok=True)
    R.to_csv(os.path.join(out_dir, "ik_report.csv"), index=False)
    return R


def main(argv=None):
    ap = argparse.ArgumentParser(description="Stage 4 IK")
    ap.add_argument("--out", default=os.path.join(get_path("output_dir"), "ik4"))
    ap.add_argument("--subjects", nargs="+", default=None)
    ap.add_argument("--free-girdle", action=argparse.BooleanOptionalAction, default=True,
                    help="sternoclavicular joints free of the shoulder rhythm (default; --no-free-girdle = MyoSuite's rhythm)")
    ap.add_argument("--trunk-from-plate", action=argparse.BooleanOptionalAction, default=True,
                    help="trunk from the chest plate alone, then the arm (default; --no-trunk-from-plate = one global fit)")
    a = ap.parse_args(argv)
    run(a.out, set(a.subjects) if a.subjects else None, free_girdle=a.free_girdle,
        trunk_from_plate=a.trunk_from_plate)


if __name__ == "__main__":
    main()
