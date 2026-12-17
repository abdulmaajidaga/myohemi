"""
Diagnostic (no model change): MyoArm's MuJoCo passive force-length curve against OpenSim's (Thelen 2003
and MoBL-ARMS 4.1), and what the passive elbow (Kodek & Munih 2003 protocol) and shoulder-rotation
(Ellis et al. 2017 posture) moments would be with those curves. Static moments only; the posture model
is not re-solved.

Curves, F_pas / F0 as a function of normalised fibre length L:
* MuJoCo (mju_muscleBias, per muscle fpmax and lmax; check_passive_triceps.bias_formula): 0 for L <= 1,
  quadratic to b = (1 + lmax) / 2, then linear. MyoArm's elbow/shoulder muscles have lmax 1.8 and
  fpmax 0.16-1.87 (TRIlong 1.871, BICshort 1.809, TMIN 1.254); wrist/hand muscles MuJoCo's defaults
  (lmax 1.6, fpmax 1.3).
* Thelen 2003 (Thelen DG, J Biomech Eng 125:70-77, doi:10.1115/1.1531112; OpenSim Thelen2003Muscle):
  (exp(kPE (L - 1) / e0) - 1) / (exp(kPE) - 1), e0 = 0.6 (strain at F0, young adults), kPE = 4 (the
  OpenSim default) and 5 (Thelen's value).
* MoBL-ARMS 4.1 (MOBL_ARMS_41.osim, Saul et al. 2015, CMBBE 18:1445, doi:10.1080/10255842.2014.916698;
  copy of the SimTK upexdyn release obtained from a GitHub mirror, credits Saul/Murray/Goehler/Daly/
  Vidt/Crouch, provenance CHECK against simtk.org/projects/upexdyn): all 50 muscles are
  Millard2012EquilibriumMuscle with one FiberForceLengthCurve, strain_at_zero_force 0,
  strain_at_one_norm_force 0.6405, stiffness_at_low_force 0.0751, stiffness_at_one_norm_force 6.3163,
  curviness 0.6658. Evaluated here with OpenSim's own construction (SmoothSegmentedFunctionFactory::
  createFiberForceLengthCurve: two quintic Bezier corners, linear past L = 1.6405). The Saul 2015 paper
  describes the SIMM/OpenSim 3 version with a Schutte (1992) muscle whose passive force starts at
  1.15 Lopt (Gonzalez et al. 1997); the 4.1 file's curve starts at 1.0 with a very soft toe.

Length mappings ("curves" in the outputs):
* mujoco, thelen_k4, thelen_k5, mobl41: each curve at MuJoCo's normalised length L (MuJoCo's own L0 =
  lengthrange span / (range1 - range0), same F0): the requested counterfactual. NB MuJoCo's L0 is not
  MoBL-ARMS' optimal fibre length (TRIlong 179 vs 134 mm), so these are not what MoBL-ARMS computes.
* mobl41_native_rigid / mobl41_native: MoBL-ARMS 4.1's own fibre mapping (its Lopt, tendon slack
  length, pennation; rigid tendon / Millard's compliant tendon at zero activation, OpenSim's
  TendonForceLengthCurve) applied to MyoArm's musculotendon lengths, MyoArm's moment arms, MuJoCo F0.
  Per-subject scaling multiplies Lopt and lTs by the muscle's length ratio (rescale_length_ranges).
* MoBL-ARMS itself (OpenSim 4.6, its own paths and moment arms): optional, `export` then
  check_passive_curve_opensim.py with an OpenSim python; compared in passive_curve_opensim_compare.csv
  and passive_curve_opensim_muscles.csv. The Millard implementation here reproduces OpenSim's tendon
  forces to 0.12 N over all muscles and exported postures (at the CSV's 6-digit lengths).

Postures: Kodek grid as check_passive_kodek (reference subject, sagittal plane, rotation 0); Ellis 2017
(elv_angle 40, elevation 90, elbow 110, forearm horizontal, pro_sup 0; as check_elbow_strength); the
task postures of passive_task_postures.csv (predicted and measured Pick/Drink; per-trial scaling here,
reference subject in the OpenSim comparison); rotation sweeps at 90 deg elevation, coronal plane with
elbow 90 (Yoshida et al. 2023's 90/90 test) and Ellis's plane with elbow 110. Rotation is reported from
the forearm-horizontal position (ir_deg, + internal; the clinical 0 of the 90/90 test).

    python -m myohemi.analysis.check_passive_curve export   # -> passive_curve_postures.csv (for OpenSim)
    python -m myohemi.analysis.check_passive_curve    # -> output/diagnostics/passive_curve_*.csv
"""
from __future__ import annotations

import os

import mujoco
import numpy as np
import pandas as pd

from myohemi.analysis.check_passive_kodek import ELBOWS, SHOULDER_FLEXION
from myohemi.analysis.check_passive_triceps import OUT, SHOULDER, Probe, bias_formula
from myohemi.models.seated import seated_model

LS = (1.1, 1.2, 1.3)
CURVES = ("mujoco", "thelen_k4", "thelen_k5", "mobl41", "mobl41_native_rigid", "mobl41_native")
DOFS = SHOULDER + ("elbow_flexion", "pro_sup")
ANGLES = ("elv_angle", "shoulder_elv", "shoulder_rot", "elbow_flexion", "pro_sup", "flexion", "deviation")

# MoBL-ARMS 4.1 (MOBL_ARMS_41.osim): optimal fibre length (m), tendon slack length (m), pennation at
# optimal (rad), max isometric force (N, for reference only). Hand intrinsics are not in MoBL-ARMS.
MOBL = {   # MyoArm names (MoBL FDSL/R/M/I -> FDS5/4/3/2, FDP likewise, EDCL/R/M/I -> EDC5/4/3/2)
    "DELT1": (0.0976, 0.0930, 0.3840, 1218.9), "DELT2": (0.1078, 0.1095, 0.2618, 1103.5),
    "DELT3": (0.1367, 0.0380, 0.3142, 201.6), "SUPSP": (0.0682, 0.0395, 0.1222, 499.2),
    "INFSP": (0.0755, 0.0308, 0.3316, 1075.8), "SUBSC": (0.0873, 0.0330, 0.3491, 1306.9),
    "TMIN": (0.0741, 0.0713, 0.4189, 269.5), "TMAJ": (0.1624, 0.0200, 0.2793, 144.0),
    "PECM1": (0.1442, 0.0028, 0.2967, 444.3), "PECM2": (0.1385, 0.0890, 0.4538, 658.3),
    "PECM3": (0.1385, 0.1320, 0.4363, 498.1), "LAT1": (0.2540, 0.1200, 0.4363, 290.5),
    "LAT2": (0.2324, 0.1765, 0.3316, 317.5), "LAT3": (0.2789, 0.1403, 0.3665, 189.0),
    "CORB": (0.0932, 0.0970, 0.4712, 208.2), "TRIlong": (0.1340, 0.1430, 0.2094, 771.8),
    "TRIlat": (0.1138, 0.0980, 0.1571, 717.5), "TRImed": (0.1138, 0.0908, 0.1571, 717.5),
    "ANC": (0.0270, 0.0180, 0.0000, 283.2), "SUP": (0.0330, 0.0280, 0.0000, 379.6),
    "BIClong": (0.1157, 0.2723, 0.0000, 525.1), "BICshort": (0.1321, 0.1923, 0.0000, 316.8),
    "BRA": (0.0858, 0.0535, 0.0000, 1177.4), "BRD": (0.1726, 0.1330, 0.0000, 276.0),
    "ECRL": (0.0810, 0.2440, 0.0000, 337.3), "ECRB": (0.0585, 0.2223, 0.1571, 252.5),
    "ECU": (0.0622, 0.2285, 0.0698, 192.9), "FCR": (0.0628, 0.2440, 0.0524, 407.9),
    "FCU": (0.0509, 0.2650, 0.2094, 479.8), "PL": (0.0638, 0.2694, 0.0698, 101.0),
    "PT": (0.0492, 0.0980, 0.1745, 557.2), "PQ": (0.0282, 0.0050, 0.1745, 284.7),
    "FDS5": (0.0515, 0.3386, 0.0873, 75.3), "FDS4": (0.0736, 0.3280, 0.0698, 171.2),
    "FDS3": (0.0749, 0.2950, 0.1222, 258.8), "FDS2": (0.0835, 0.2750, 0.1047, 162.5),
    "FDP5": (0.0749, 0.2819, 0.1396, 236.8), "FDP4": (0.0798, 0.2915, 0.1222, 172.9),
    "FDP3": (0.0835, 0.3030, 0.1047, 212.4), "FDP2": (0.0749, 0.3015, 0.1222, 197.3),
    "EDC5": (0.0650, 0.3350, 0.0349, 39.4), "EDC4": (0.0626, 0.3650, 0.0524, 109.2),
    "EDC3": (0.0724, 0.3650, 0.0524, 94.4), "EDC2": (0.0700, 0.3650, 0.0524, 48.8),
    "EDM": (0.0675, 0.3350, 0.0524, 72.4), "EIP": (0.0589, 0.2100, 0.1047, 47.3),
    "EPL": (0.0540, 0.2305, 0.1047, 88.3), "EPB": (0.0675, 0.1155, 0.1222, 46.0),
    "FPL": (0.0552, 0.1970, 0.1222, 201.0), "APL": (0.0713, 0.1295, 0.1396, 116.7),
}


# ------------------------------------------------------------------ curves
def thelen(L, k=4.0, e0=0.6):
    L = np.asarray(L, float)
    return np.where(L > 1.0, (np.exp(k * (L - 1.0) / e0) - 1.0) / (np.exp(k) - 1.0), 0.0)


def _corner(x0, y0, dydx0, x1, y1, dydx1, c):
    """SegmentedQuinticBezierToolkit::calcQuinticBezierCornerControlPoints."""
    xc = (y1 - y0 - x1 * dydx1 + x0 * dydx0) / (dydx0 - dydx1)
    yc = (xc - x1) * dydx1 + y1
    x0m, y0m = x0 + c * (xc - x0), y0 + c * (yc - y0)
    x1m, y1m = x1 + c * (xc - x1), y1 + c * (yc - y1)
    return np.array([x0, x0m, x0m, x1m, x1m, x1]), np.array([y0, y0m, y0m, y1m, y1m, y1])


def _bezier(p, u):
    b = [1, 5, 10, 10, 5, 1]
    return sum(b[i] * (1 - u) ** (5 - i) * u ** i * p[i] for i in range(6))


class _Smooth:
    """Two quintic Bezier corners from (x0, 0) to (x1, y1), linear with slope k_end beyond x1 (OpenSim
    SmoothSegmentedFunction), evaluated by dense sampling of the Bezier parameter."""

    def __init__(self, segments, x0, x1, y1, k_end):
        u = np.linspace(0, 1, 4001)
        self.x = np.concatenate([_bezier(sx, u) for sx, _ in segments])
        self.y = np.concatenate([_bezier(sy, u) for _, sy in segments])
        self.x0, self.x1, self.y1, self.k_end = x0, x1, y1, k_end

    def __call__(self, L):
        L = np.asarray(L, float)
        out = np.where(L <= self.x0, 0.0, np.interp(L, self.x, self.y))
        return np.where(L >= self.x1, self.y1 + self.k_end * (L - self.x1), out)


def millard_fiber(e_zero=0.0, e_iso=0.6405, k_low=0.0751, k_iso=6.3163, curviness=0.6658):
    """OpenSim FiberForceLengthCurve (SmoothSegmentedFunctionFactory::createFiberForceLengthCurve)."""
    c = 0.1 + 0.8 * curviness
    x0, x1 = 1 + e_zero, 1 + e_iso
    dx = min(0.1 / k_iso, 0.1 * (x1 - x0))
    xlow = x0 + dx
    ylow = k_low * (xlow - (x0 + 0.5 * dx))
    return _Smooth([_corner(x0, 0, 0, xlow, ylow, k_low, c), _corner(xlow, ylow, k_low, x1, 1, k_iso, c)],
                   x0, x1, 1.0, k_iso)


def millard_tendon(e_iso=0.033, k_iso=37.393, f_toe=0.2255, curviness=0.4504):
    """OpenSim TendonForceLengthCurve (SmoothSegmentedFunctionFactory::createTendonForceLengthCurve)."""
    c = 0.1 + 0.8 * curviness
    x_iso = 1 + e_iso
    x_toe = (f_toe - 1) / k_iso + x_iso
    x_foot = 1 + (x_toe - 1) / 10
    y_mid = 0.5 * f_toe
    x_mid = (y_mid - 1) / k_iso + x_iso
    k_mid = y_mid / (x_mid - x_foot)
    x_ctrl = x_foot + 0.5 * (x_mid - x_foot)
    y_ctrl = k_mid * (x_ctrl - x_foot)
    return _Smooth([_corner(1.0, 0, 0, x_ctrl, y_ctrl, k_mid, c), _corner(x_ctrl, y_ctrl, k_mid, x_toe, f_toe, k_iso, c)],
                   1.0, x_toe, f_toe, k_iso)


MILLARD = millard_fiber()          # MoBL-ARMS 4.1, the same curve in all 50 muscles
TENDON = millard_tendon()          # idem
RIGID_TENDON = {"PECM1"}           # ignore_tendon_compliance true in MOBL_ARMS_41.osim


# ------------------------------------------------------------------ per-muscle passive forces
class Muscles:
    """Per-muscle MuJoCo and MoBL parameters of a compiled model (scaled or not)."""

    def __init__(self, m, ref_lr=None):
        self.m = m
        self.idx = np.where(m.actuator_dyntype == mujoco.mjtDyn.mjDYN_MUSCLE)[0]
        self.names = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, i) for i in self.idx]
        g = m.actuator_biasprm[self.idx]
        self.r0, self.r1, self.F0, self.lmax, self.fpmax = g[:, 0], g[:, 1], g[:, 2], g[:, 5], g[:, 7]
        lr = m.actuator_lengthrange[self.idx]
        self.lr0 = lr[:, 0]
        self.L0 = (lr[:, 1] - lr[:, 0]) / (self.r1 - self.r0)
        k = np.ones(len(self.idx)) if ref_lr is None else lr[:, 0] / ref_lr[:, 0]
        mob = np.array([MOBL.get(n, (np.nan,) * 4) for n in self.names])
        self.lopt, self.lts, self.alpha = mob[:, 0] * k, mob[:, 1] * k, mob[:, 2]

    def L(self, length):
        return self.r0 + (length - self.lr0) / self.L0

    def L_native(self, length, compliant=True):
        """MoBL-ARMS normalised fibre length and passive tendon force / F0 at this musculotendon length.

        Rigid: lf cos(alpha) = lMT - lTs. Compliant (Millard equilibrium at zero activation and velocity):
        f_T((lMT - lf cos alpha) / lTs) = f_PE(lf / Lopt) cos alpha, solved by bisection on lf / Lopt in
        [1, rigid value] (both sides monotone; f_PE = 0 below 1)."""
        h = self.lopt * np.sin(self.alpha)
        along = length - self.lts
        rigid = np.sqrt(np.maximum(along, 0.0) ** 2 + h ** 2) / self.lopt

        def cos(Ln):
            lf = Ln * self.lopt
            return np.sqrt(np.maximum(lf ** 2 - h ** 2, 0.0)) / lf

        def resid(Ln):
            lf = Ln * self.lopt
            return TENDON((length - lf * cos(Ln)) / self.lts) - MILLARD(Ln) * cos(Ln)

        Ln = rigid.copy()
        free = compliant & (rigid > 1) & ~np.isin(self.names, list(RIGID_TENDON))
        lo, hi = np.ones_like(rigid), rigid.copy()
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            pos = resid(mid) > 0
            lo, hi = np.where(pos, mid, lo), np.where(pos, hi, mid)
        Ln = np.where(free, 0.5 * (lo + hi), Ln)
        f = np.where(along > 0, MILLARD(Ln) * cos(Ln), 0.0)
        bad = np.isnan(self.lopt)
        return np.where(bad, np.nan, Ln), np.where(bad, np.nan, f)

    def fractions(self, length):
        """F_pas / F0 along the tendon per curve, and the normalised lengths (MuJoCo; MoBL compliant)."""
        L = self.L(length)
        Lr, fr = self.L_native(length, compliant=False)
        Ln, fn = self.L_native(length, compliant=True)
        f = dict(mujoco=np.array([-bias_formula(l, 1.0, a, b) for l, a, b in zip(L, self.lmax, self.fpmax)]),
                 thelen_k4=thelen(L, 4.0), thelen_k5=thelen(L, 5.0), mobl41=MILLARD(L),
                 mobl41_native_rigid=fr, mobl41_native=fn)
        return f, L, Ln


def statics(pr, M, x):
    """Per-muscle generalised moment arm (independent coordinates; elbow DOF raw) and lengths at x."""
    m, d = pr.m, pr.d
    pr.P.set(x)
    d.act[:] = 0.0
    d.ctrl[:] = 0.0
    mujoco.mj_forward(m, d)
    R = np.zeros((m.nu, m.nv))
    mujoco.mju_sparse2dense(R, d.actuator_moment, d.moment_rownnz, d.moment_rowadr, d.moment_colind)
    RG = (R @ pr.P.G(x))[M.idx]
    return dict(RG=RG, R_elbow=R[M.idx, pr.elbow_dof], length=d.actuator_length[M.idx].copy(),
                F_mj=d.actuator_force[M.idx].copy())


def moments(pr, M, x):
    """Per-curve per-muscle passive moments (Nm, + = increasing coordinate) on DOFS, elbow on the raw DOF."""
    s = statics(pr, M, x)
    f, L, Ln = M.fractions(s["length"])
    out = {}
    for c in CURVES:
        F = -M.F0 * np.nan_to_num(f[c])                  # MuJoCo sign: tension is negative
        tau = s["RG"] * F[:, None]
        out[c] = {dof: tau[:, pr.k[dof]] for dof in DOFS}
        out[c]["elbow_raw"] = s["R_elbow"] * F
        out[c]["frac"] = f[c]
    return out, L, Ln, s


# ------------------------------------------------------------------ 1. curve table
def curve_table(M):
    T = pd.DataFrame(dict(muscle=M.names, F0_N=M.F0, range0=M.r0, range1=M.r1, lmax=M.lmax, fpmax=M.fpmax,
                          mujoco_L0_mm=1000 * M.L0, mobl_Lopt_mm=1000 * M.lopt, mobl_lTs_mm=1000 * M.lts,
                          mobl_pennation_deg=np.degrees(M.alpha)))
    for L in LS:
        T[f"mujoco_{L}"] = [-bias_formula(L, 1.0, a, b) for a, b in zip(M.lmax, M.fpmax)]
        T[f"thelen_k4_{L}"] = float(thelen(L, 4.0))
        T[f"thelen_k5_{L}"] = float(thelen(L, 5.0))
        T[f"mobl41_{L}"] = float(MILLARD(L))
        # MoBL-ARMS native, at the musculotendon length where MuJoCo's L equals this value
        length = M.lr0 + (L - M.r0) * M.L0
        Lr, fr = M.L_native(length, compliant=False)
        Ln, fn = M.L_native(length, compliant=True)
        T[f"native_rigid_Lnorm_{L}"], T[f"mobl41_native_rigid_{L}"] = Lr, fr
        T[f"native_Lnorm_{L}"], T[f"mobl41_native_{L}"] = Ln, fn
    return T


# ------------------------------------------------------------------ 2. Kodek counterfactual
KODEK = {-69: "-1 to +2.6 (6 subj., arm low, Fig. 9) / -1 to +2 (1 subj., Fig. 7)",
         -40: "-1 to +2 (1 subj., Fig. 7)", -16: "3.5-4.1 at elbow 90-105 (1 subj., Fig. 7)",
         10: "3.5-4.1 at elbow 90-105 (1 subj., Fig. 7)", 36: "3.5-4.1 at elbow 90-105 (1 subj., Fig. 7)"}


def kodek(pr, M):
    rows = []
    for q1, elv in SHOULDER_FLEXION.items():
        for e in ELBOWS:
            x = pr.x(elv_angle=90.0, shoulder_elv=elv, shoulder_rot=0.0, elbow_flexion=float(e))
            out, L, Ln, s = moments(pr, M, x)
            row = dict(q1_deg=q1, shoulder_elv=elv, elbow_flexion=int(e), kodek_Nm=KODEK[q1],
                       mujoco_check_Nm=-float((s["R_elbow"] * s["F_mj"]).sum()),
                       TRIlong_L=L[M.names.index("TRIlong")], TRIlong_Lnative=Ln[M.names.index("TRIlong")])
            for c in CURVES:
                row[f"{c}_ext_Nm"] = -float(np.nansum(out[c]["elbow_raw"]))
            rows.append(row)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ 3. Ellis 2017 posture
def ellis(m, pr, M):
    from myohemi.analysis.bench_validation_ellis2017 import forearm_horizontal_rot
    rot = forearm_horizontal_rot(m, 110)
    x = pr.x(elv_angle=40.0, shoulder_elv=90.0, shoulder_rot=rot, elbow_flexion=110.0, pro_sup=0.0)
    out, L, Ln, s = moments(pr, M, x)
    rows = []
    for i, n in enumerate(M.names):
        row = dict(muscle=n, L=L[i], L_native=Ln[i])
        for c in CURVES:
            row[f"{c}_frac"] = out[c]["frac"][i]
            for dof in ("elbow_flexion", "shoulder_rot", "shoulder_elv", "elv_angle"):
                row[f"{c}_{dof}_Nm"] = out[c][dof][i]
        rows.append(row)
    T = pd.DataFrame(rows)
    tot = {"muscle": "TOTAL"}
    tot.update({k: T[k].sum() for k in T.columns if k.endswith("_Nm")})
    T = pd.concat([T, pd.DataFrame([tot])], ignore_index=True)
    T.attrs["shoulder_rot_deg"] = rot
    return T, rot


# ------------------------------------------------------------------ 4. task postures
def task_postures(M_ref_lr):
    from myohemi.utils.config import get_path
    T = pd.read_csv(os.path.join(OUT, "passive_task_postures.csv"), dtype={"trial": str})
    rep = pd.read_csv(os.path.join(get_path("output_dir"), "ik4", "ik_report.csv")).drop_duplicates("trial")
    scale = rep.set_index("trial")[["s_upper", "s_fore"]]
    cache, tot, per = {}, [], []
    for _, r in T.iterrows():
        if r.trial not in cache:
            mm = seated_model(*scale.loc[r.trial])
            cache[r.trial] = (Probe(mm), Muscles(mm, M_ref_lr))
        pr, M = cache[r.trial]
        ang = {k: r[k] for k in ("elv_angle", "shoulder_elv", "shoulder_rot", "elbow_flexion", "pro_sup",
                                 "flexion", "deviation") if pd.notna(r[k])}
        out, L, Ln, s = moments(pr, M, pr.x(**ang))
        key = dict(group=r.group, trial=r.trial, phase=r.phase, posture=r.posture)
        row = dict(key, elbow_check_Nm=float((s["R_elbow"] * s["F_mj"]).sum()), elbow_csv_Nm=r.elbow_passive_Nm)
        for c in CURVES:
            for dof in DOFS:
                row[f"{c}_{dof}_Nm"] = float(np.nansum(out[c][dof]))
        tot.append(row)
        for i, n in enumerate(M.names):
            per.append(dict(key, muscle=n, L=L[i], L_native=Ln[i], **{
                f"{c}_{q}": (out[c]["frac"][i] if q == "frac" else out[c][q][i])
                for c in ("mujoco", "thelen_k4", "mobl41_native") for q in ("frac", "elbow_flexion",
                                                                           "shoulder_rot", "shoulder_elv")}))
    P = pd.DataFrame(per)
    agg = P.groupby(["phase", "muscle"]).agg(
        n=("L", "size"), L_median=("L", "median"), L_max=("L", "max"), L_native_median=("L_native", "median"),
        **{f"{c}_{q}_median": (f"{c}_{q}", "median") for c in ("mujoco", "thelen_k4", "mobl41_native")
           for q in ("frac", "elbow_flexion", "shoulder_rot", "shoulder_elv")}).reset_index()
    return pd.DataFrame(tot), agg


# ------------------------------------------------------------------ 5. rotation sweep (Yoshida 2023 posture)
SWEEPS = {"coronal_e90": dict(elv_angle=0.0, elbow_flexion=90.0),     # Yoshida et al. 2023: 90/90, coronal
          "ellis_e110": dict(elv_angle=40.0, elbow_flexion=110.0)}    # Ellis 2017's plane and elbow
ROTS = np.arange(-90.0, 120.1, 5.0)


def rot_sweep(pr, M):
    """Passive shoulder_rot moment (+ = internal rotation) over rotation at 90 deg elevation. ir_deg is
    rotation from the forearm-horizontal position (the clinical 0 deg of the 90/90 test)."""
    rows = []
    for name, base in SWEEPS.items():
        up = [pr.forearm_z(pr.x(shoulder_elv=90.0, shoulder_rot=r, **base))[2] for r in ROTS]
        r0 = float(np.interp(0.0, -np.array(up), ROTS))          # forearm up-component falls with rot
        for r, u in zip(ROTS, up):
            out, L, Ln, s = moments(pr, M, pr.x(shoulder_elv=90.0, shoulder_rot=float(r), **base))
            i = M.names.index("TRIlong")
            row = dict(sweep=name, shoulder_rot=r, ir_deg=r - r0, forearm_up=u, TRIlong_L=L[i],
                       TRIlong_rot_arm_mm=1000 * s["RG"][i, pr.k["shoulder_rot"]])
            for c in CURVES:
                row[f"{c}_rot_Nm"] = float(np.nansum(out[c]["shoulder_rot"]))
                row[f"{c}_TRIlong_rot_Nm"] = float(out[c]["shoulder_rot"][i])
            rows.append(row)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ 6. MoBL-ARMS in OpenSim (optional)
OSIM_IN = os.path.join(OUT, "passive_curve_postures.csv")      # written by `export`
OSIM_OUT = os.path.join(OUT, "passive_curve_opensim.csv")      # written by check_passive_curve_opensim.py
# OpenSim path artefacts in MOBL_ARMS_41.osim, excluded from the OpenSim totals: EDCM's fibre is at
# 1.86-1.91 Lopt (222-254 N) in every posture including the zero pose; TMIN's wrap fails at large
# internal rotation (fibre 3.6-25 Lopt).
OSIM_EXCLUDED = ("EDCM", "TMIN")
MAIN_PASSIVE = ("TRIlong", "TRIlat", "TRImed", "DELT2", "DELT3", "BRD", "BIClong", "BICshort", "INFSP", "TMIN")


def export(m, pr):
    """Postures for the OpenSim helper: every MuJoCo joint value (girdle rhythm included) and MyoArm's
    musculotendon lengths."""
    from myohemi.analysis.bench_validation_ellis2017 import forearm_horizontal_rot
    P = [dict(set="kodek", elv_angle=90.0, shoulder_elv=elv, shoulder_rot=0.0, elbow_flexion=float(e))
         for elv in SHOULDER_FLEXION.values() for e in ELBOWS]
    P.append(dict(set="ellis", elv_angle=40.0, shoulder_elv=90.0, shoulder_rot=forearm_horizontal_rot(m, 110),
                  elbow_flexion=110.0))
    P += [dict(set=f"sweep_{n}", shoulder_elv=90.0, shoulder_rot=float(r), **b) for n, b in SWEEPS.items() for r in ROTS]
    # task postures (predicted and measured Pick / Drink) on the reference subject: like for like with OpenSim
    T = pd.read_csv(os.path.join(OUT, "passive_task_postures.csv"), dtype={"trial": str})
    for _, r in T.iterrows():
        P.append(dict(set=f"task_{r.phase}_{r.posture}_{r.group}", trial=r.trial,
                      **{a: r[a] for a in ANGLES if pd.notna(r[a])}))
    names = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, i) for i in range(m.nu)]
    rows = []
    for k, p in enumerate(P):
        pr.P.set(pr.x(**{c: v for c, v in p.items() if c in ANGLES}))
        mujoco.mj_forward(m, pr.d)
        q = {f"q_{mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, j)}": pr.d.qpos[m.jnt_qposadr[j]]
             for j in range(m.njnt) if int(m.jnt_type[j]) in (int(mujoco.mjtJoint.mjJNT_HINGE), int(mujoco.mjtJoint.mjJNT_SLIDE))}
        rows.append(dict(idx=k, **p, **q, **{f"L_{n}": pr.d.actuator_length[i] for i, n in enumerate(names)}))
    T = pd.DataFrame(rows)
    T.to_csv(OSIM_IN, index=False, float_format="%.7g")
    print(T.shape, "->", OSIM_IN)


MOBL_TO_MYOARM = {"FDSL": "FDS5", "FDSR": "FDS4", "FDSM": "FDS3", "FDSI": "FDS2", "FDPL": "FDP5", "FDPR": "FDP4",
                  "FDPM": "FDP3", "FDPI": "FDP2", "EDCL": "EDC5", "EDCR": "EDC4", "EDCM": "EDC3", "EDCI": "EDC2"}


def opensim_compare(pr, M):
    """MyoArm (MuJoCo) vs MoBL-ARMS 4.1 (OpenSim) at the exported postures: TRIlong length, force and
    moment arms, and the total passive elbow and shoulder_rot moments. Also checks this module's Millard
    implementation against OpenSim's tendon forces."""
    if not os.path.exists(OSIM_OUT):
        print("no", OSIM_OUT, "(run check_passive_curve_opensim.py with an OpenSim python); skipped")
        return None
    P = pd.read_csv(OSIM_IN)
    O = pd.read_csv(OSIM_OUT)
    O["mj"] = O.muscle.map(lambda n: MOBL_TO_MYOARM.get(n, n))
    err = []
    for _, g in O.groupby("idx"):
        g = g.set_index("mj").reindex(M.names)
        _, f = M.L_native(g.length.values)
        ok = np.isfinite(f) & np.isfinite(g.tendon_force.values)
        err.append(np.abs(f[ok] * g.F0.values[ok] - g.tendon_force.values[ok]).max())
    print("max |Millard here - OpenSim| tendon force over all muscles and postures (N): %.3f" % max(err))
    for c in ("elbow_flexion", "shoulder_rot"):
        O[f"M_{c}"] = O.tendon_force * O[f"r_{c}"]
    keep = ~O.muscle.isin(OSIM_EXCLUDED)
    tot = O[keep].groupby("idx")[["M_elbow_flexion", "M_shoulder_rot"]].sum().add_prefix("osim_")
    tl = O[O.muscle == "TRIlong"].set_index("idx")
    rows, per = [], []
    i = M.names.index("TRIlong")
    for _, p in P.iterrows():
        x = pr.x(**{c: p[c] for c in ANGLES if c in p and pd.notna(p[c])})
        out, L, Ln, s = moments(pr, M, x)
        t = tl.loc[p.idx]
        rows.append(dict(set=p.set, elv_angle=p.elv_angle, shoulder_elv=p.shoulder_elv, shoulder_rot=p.shoulder_rot,
                         elbow_flexion=p.elbow_flexion,
                         TRIlong_len_mujoco_mm=1000 * s["length"][i], TRIlong_len_osim_mm=1000 * t.length,
                         TRIlong_F_mujoco_N=-s["F_mj"][i], TRIlong_F_osim_N=t.tendon_force, TRIlong_fiber_osim=t.fiber_norm,
                         TRIlong_rot_arm_mujoco_mm=1000 * s["RG"][i, pr.k["shoulder_rot"]],
                         TRIlong_rot_arm_osim_mm=1000 * t.r_shoulder_rot,
                         TRIlong_elbow_arm_mujoco_mm=1000 * s["R_elbow"][i], TRIlong_elbow_arm_osim_mm=1000 * t.r_elbow_flexion,
                         elbow_mujoco_Nm=float(np.nansum(out["mujoco"]["elbow_raw"])),
                         elbow_osim_Nm=tot.loc[p.idx, "osim_M_elbow_flexion"],
                         rot_mujoco_Nm=float(np.nansum(out["mujoco"]["shoulder_rot"])),
                         rot_osim_Nm=tot.loc[p.idx, "osim_M_shoulder_rot"],
                         TRIlong_rot_mujoco_Nm=float(out["mujoco"]["shoulder_rot"][i]),
                         TRIlong_rot_osim_Nm=t.tendon_force * t.r_shoulder_rot))
        g = O[O.idx == p.idx].set_index("mj").reindex(M.names)
        for j, n in enumerate(M.names):
            if n in MAIN_PASSIVE:
                per.append(dict(set=p.set, idx=p.idx, muscle=n, F_mujoco_frac=-s["F_mj"][j] / M.F0[j],
                                F_osim_frac=g.tendon_force.iloc[j] / g.F0.iloc[j],
                                len_diff_mm=1000 * (s["length"][j] - g.length.iloc[j]),
                                **{f"{c}_mujoco_Nm": float(out["mujoco"][c][j]) for c in ("elbow_flexion", "shoulder_rot", "shoulder_elv")},
                                elbow_flexion_osim_Nm=g.tendon_force.iloc[j] * g.r_elbow_flexion.iloc[j],
                                shoulder_rot_osim_Nm=g.tendon_force.iloc[j] * g.r_shoulder_rot.iloc[j],
                                shoulder_elv_osim_Nm=g.tendon_force.iloc[j] * g.r_shoulder_elv.iloc[j]))
    return pd.DataFrame(rows), pd.DataFrame(per)


def main():
    os.makedirs(OUT, exist_ok=True)
    m = seated_model()
    pr = Probe(m)
    M = Muscles(m)
    assert abs(MILLARD(1.6405) - 1.0) < 1e-3 and MILLARD(1.0) == 0.0
    C = curve_table(M)
    C.round(4).to_csv(os.path.join(OUT, "passive_curve_table.csv"), index=False)
    arm = C[C.muscle.isin(MOBL)]
    cols = ["muscle", "fpmax"] + [f"{c}_{L}" for L in LS for c in ("mujoco", "thelen_k4", "mobl41",
                                                                   "mobl41_native_rigid", "mobl41_native")]
    print("F_pas/F0 at L = 1.1 / 1.2 / 1.3 (mobl41_native: at the musculotendon length of that MuJoCo L)")
    print(arm[cols].round(3).to_string(index=False))

    K = kodek(pr, M)
    K.round(4).to_csv(os.path.join(OUT, "passive_curve_kodek.csv"), index=False)
    print("\nKodek grid, extension moment (Nm) at elbow 90/100/110, per curve:")
    print(K[K.elbow_flexion.isin([90, 100, 110])].pivot_table(
        index=["shoulder_elv", "elbow_flexion"], values=[f"{c}_ext_Nm" for c in CURVES]).round(2).to_string())

    E, rot = ellis(m, pr, M)
    E.round(4).to_csv(os.path.join(OUT, "passive_curve_ellis.csv"), index=False)
    print(f"\nEllis 2017 posture (shoulder_rot {rot:.1f} deg), totals (Nm):")
    print(E[E.muscle == "TOTAL"][[f"{c}_{d}_Nm" for c in CURVES for d in ("shoulder_rot", "elbow_flexion")]]
          .round(2).T.to_string())
    big = E[(E.muscle != "TOTAL")].assign(a=lambda t: t.mujoco_shoulder_rot_Nm.abs()).nlargest(6, "a")
    print(big[["muscle", "L", "L_native", "mujoco_frac", "thelen_k4_frac", "mobl41_native_rigid_frac", "mobl41_native_frac",
               "mujoco_shoulder_rot_Nm", "thelen_k4_shoulder_rot_Nm", "mobl41_native_shoulder_rot_Nm"]]
          .round(3).to_string(index=False))

    T, A = task_postures(m.actuator_lengthrange[M.idx].copy())
    T.round(4).to_csv(os.path.join(OUT, "passive_curve_task_totals.csv"), index=False)
    A.round(4).to_csv(os.path.join(OUT, "passive_curve_task_muscles.csv"), index=False)
    print("\nmax |recomputed - passive_task_postures.csv| elbow:", float((T.elbow_check_Nm - T.elbow_csv_Nm).abs().max()))
    print(T.groupby(["group", "phase", "posture"])[[f"{c}_{d}_Nm" for c in CURVES for d in
                                                     ("elbow_flexion", "shoulder_rot")]].median().round(2).T.to_string())
    for ph in ("pick", "drink"):
        a = A[A.phase == ph].assign(s=lambda t: t.mujoco_elbow_flexion_median.abs() + t.mujoco_shoulder_rot_median.abs()
                                    + t.mujoco_shoulder_elv_median.abs()).nlargest(8, "s")
        print(f"\n{ph}: muscles with the largest median passive moments (MuJoCo curve)")
        print(a.drop(columns="s").round(3).to_string(index=False))

    R = rot_sweep(pr, M)
    R.round(4).to_csv(os.path.join(OUT, "passive_curve_rotation.csv"), index=False)
    print("\nrotation sweeps, passive shoulder_rot moment (Nm, + internal):")
    print(R[R.ir_deg.round().isin([-30, 0, 30, 45, 65]) | (R.shoulder_rot % 30 == 0)].round(2).to_string(index=False))

    res = opensim_compare(pr, M)
    if res is not None:
        C2, PM = res
        C2.round(4).to_csv(os.path.join(OUT, "passive_curve_opensim_compare.csv"), index=False)
        print(C2[C2.set.isin(["ellis"]) | (C2.elbow_flexion.isin([90, 110]) & (C2.set == "kodek"))
                 | (C2.shoulder_rot % 30 == 0) & C2.set.str.startswith("sweep")].round(2).T.to_string())
        PM["group"] = PM.set.str.replace(r"_(healthy|stroke)$", "", regex=True)
        S = PM[PM.set.str.startswith("task") | (PM.set == "ellis")].groupby(["group", "muscle"]).median(
            numeric_only=True).drop(columns="idx").reset_index()
        S.round(4).to_csv(os.path.join(OUT, "passive_curve_opensim_muscles.csv"), index=False)
        print("\nmedian per muscle, task postures (reference subject) and Ellis: MyoArm vs MoBL-ARMS 4.1 in OpenSim")
        print(S.round(3).to_string(index=False))


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "export":
        _m = seated_model()
        export(_m, Probe(_m))
    else:
        main()
