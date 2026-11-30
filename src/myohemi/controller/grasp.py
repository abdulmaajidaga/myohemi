"""
Power grasp of the drinking glass (decision.md 14): the hand's posture around the glass and
the contacts through which the glass is held.

    python -m myohemi.controller.grasp        # recompute -> controller/grasp.json

The glass is the cylinder of ``posture.GLASS_RADIUS`` / ``GLASS_HEIGHT``, placed where
``Posture.glass_axis`` puts it (axis along the grip line, radius + palm skin from the
MCP-line midpoint) and centred on the MCP line. MyoArm's hand is not scaled with the
subject (``myoarm.scale_segments`` scales the upper arm and forearm only), so the grasp is
the same for every subject and is computed once.

* **Fingers**: each joint closed in turn (MCP, PIP, DIP), by bisection, until a collision
  capsule distal to it touches the glass (``mj_geomDistance``); MCP abduction 0.
* **Thumb**: at MyoArm's rest it lies inside the glass (no thenar soft tissue). Posture of
  maximal opposition: the thumb tip touching the glass's side (5 mm short of either end), no
  thumb capsule inside the glass, the tip as far round the glass axis from the fingers'
  contacts as the joints allow (grid, then SLSQP).
* **Contacts**: every finger, thumb and palm capsule within ``CONTACT_TOL`` of the glass at
  the grasp, at its closest point; the contact normal is the glass's outward radial
  direction there. Stored in the body's frame (body name, point, normal).
"""
from __future__ import annotations

import functools
import itertools
import json
import os

import mujoco
import numpy as np

GRASP_FILE = os.path.join(os.path.dirname(__file__), "grasp.json")
FINGER_CHAINS = {k: (f"mcp{k}_flexion", f"pm{k}_flexion", f"md{k}_flexion") for k in (2, 3, 4, 5)}
THUMB_JOINTS = ("cmc_flexion", "cmc_abduction", "mp_flexion", "ip_flexion")
HAND_JOINTS = tuple(j for c in FINGER_CHAINS.values() for j in c) + tuple(f"mcp{k}_abduction" for k in (2, 3, 4, 5)) + THUMB_JOINTS
THUMB_TIP_GEOMS = ("distal_thumb_coll_r", "distal_thumb_coll_2_r")
HAND_GEOM_KEYS = ("mc", "ph", "thumb")            # collision capsules of the palm, fingers and thumb
# Joints locked at their grasp angle (equilibrium carried by the lock, as pinned joints): the
# finger DIPs and the thumb's MP and IP. With every hand joint held, the equilibrium is infeasible
# at some arm postures (a feasibility LP over 24 postures, with and without the glass load: up to
# 0.10 Nm at the middle-finger DIP, 0.06 Nm at the thumb MP, all in these joints): MyoArm has no
# extensor mechanism (lateral bands) to set the DIPs independently and lacks the thenar muscles
# (abductor / flexor pollicis brevis, adductor pollicis) acting on the thumb MP. With these six
# locked every tested posture is feasible (decision.md 14).
GRASP_LOCKED = ("md2_flexion", "md3_flexion", "md4_flexion", "md5_flexion", "mp_flexion", "ip_flexion")
CONTACT_TOL = 1e-3                                # m: a capsule this close to the glass touches it
END_MARGIN = 0.005                                # m: thumb tip contact kept this far from the glass ends
# Normal stiffness of the hand's soft tissue (decision.md 14): Pérez-González, Vergara & Sancho-Bru
# 2013 (J Biomech 46:2644, pdfs/8.pdf), Table 4: mean stiffness (N/mm), 20 healthy subjects, 3.8 mm
# flat indenter, force intervals 0-1, 1-2, ..., 5-6 N. Regions used by the grasp's contacts:
# DP_F distal phalanges of the fingers, DP_T distal phalanx of the thumb, MP intermediate
# phalanges, PP proximal phalanges (fingers and thumb), D_Palm distal palm except under the middle
# finger (the 2nd / 5th metacarpal contacts are ~10 mm proximal to the MCP joints). Not used by
# the posture solver: compliant contacts were built and removed (decision.md 14) -- the contact
# forces reach the arm only through their net wrench (= the glass weight), so compliance changes
# neither the commands nor the posture, only how the force is shared among the contacts.
TISSUE_STIFFNESS = {
    "DP_F": (0.27, 1.86, 3.61, 4.72, 6.12, 6.88),
    "DP_T": (0.23, 1.37, 2.45, 3.25, 4.20, 4.67),
    "MP": (0.35, 1.48, 2.60, 3.45, 4.41, 4.64),
    "PP": (0.28, 1.18, 1.95, 2.33, 2.88, 2.95),
    "D_Palm": (0.30, 1.25, 1.78, 1.95, 2.03, 1.87),
}
CONTACT_REGION = {"distal_thumb": "DP_T", "proximal_thumb": "PP", "secondmc": "D_Palm", "fifthmc": "D_Palm",
                  **{b: "DP_F" for b in ("distph2", "distph3", "distph4", "distph5")},
                  **{b: "MP" for b in ("midph2", "midph3", "midph4", "midph5")},
                  **{b: "PP" for b in ("2proxph", "3proxph", "4proxph", "5proxph")}}


def contact_stiffness(body, interval=1):
    """Normal tissue stiffness (N/m) under a grasp contact on `body`, Pérez-González et al.
    2013 Table 4, force interval `interval` (0: 0-1 N, 1: 1-2 N, ..., 5: 5-6 N)."""
    return 1000.0 * TISSUE_STIFFNESS[CONTACT_REGION[body]][interval]


def _glass_spec_model():
    """Seated model (unscaled) with the glass as a non-colliding cylinder geom on the lunate."""
    from myohemi.controller.posture import GLASS_HEIGHT, GLASS_RADIUS, Posture
    from myohemi.models.seated import seated_spec
    m0 = seated_spec().compile()
    P = Posture(m0)
    A, u = P.glass_axis(np.zeros(len(P.names)))
    lun = mujoco.mj_name2id(m0, mujoco.mjtObj.mjOBJ_BODY, "lunate")
    R, p = P.d.xmat[lun].reshape(3, 3), P.d.xpos[lun]
    spec = seated_spec()
    g = spec.body("lunate").add_geom()
    g.name, g.type = "glass_cyl", mujoco.mjtGeom.mjGEOM_CYLINDER
    g.size = [GLASS_RADIUS, GLASS_HEIGHT / 2, 0]
    g.pos = R.T @ (A - p)
    q = np.zeros(4)
    mujoco.mju_quatZ2Vec(q, R.T @ u)
    g.quat = q
    g.contype, g.conaffinity, g.rgba = 0, 0, [0.5, 0.7, 1.0, 0.35]
    return spec.compile()


def _descendant_geoms(m, joint):
    b0 = m.jnt_bodyid[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, joint)]
    def under(b):
        while b > 0:
            if b == b0:
                return True
            b = m.body_parentid[b]
        return False
    return [g for g in range(m.ngeom) if m.geom_contype[g] and under(m.geom_bodyid[g])]


def _gap(m, d, g, cyl):
    ft = np.zeros(6)
    return mujoco.mj_geomDistance(m, d, g, cyl, 0.2, ft), ft[:3].copy()   # distance, point on g


def _close_finger(m, d, joints, cyl):
    for jn in joints:
        j = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, jn)
        a = m.jnt_qposadr[j]
        gs = _descendant_geoms(m, jn)
        gap = lambda: min(_gap(m, d, g, cyl)[0] for g in gs)
        lo, hi = m.jnt_range[j]
        d.qpos[a] = lo
        mujoco.mj_kinematics(m, d)
        if gap() <= 0:                         # this segment already touches: chain closed
            return
        d.qpos[a] = hi
        mujoco.mj_kinematics(m, d)
        if gap() > 0:                          # never touches within range: full flexion
            continue
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            d.qpos[a] = mid
            mujoco.mj_kinematics(m, d)
            lo, hi = (mid, hi) if gap() > 0 else (lo, mid)
        d.qpos[a] = lo
        mujoco.mj_kinematics(m, d)


def compute_grasp(grid=12):
    """Grasp posture and contacts (see module docstring). Returns a JSON-able dict."""
    from scipy.optimize import minimize
    from myohemi.controller.posture import GLASS_HEIGHT
    m = _glass_spec_model()
    d = mujoco.MjData(m)
    d.qpos[:] = m.qpos0
    mujoco.mj_kinematics(m, d)
    cyl = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, "glass_cyl")
    C, ax = d.geom_xpos[cyl].copy(), d.geom_xmat[cyl].reshape(3, 3)[:, 2].copy()
    radial = lambda p: (lambda v: v / np.linalg.norm(v))((p - C) - ((p - C) @ ax) * ax)
    for chain in FINGER_CHAINS.values():
        _close_finger(m, d, chain, cyl)
    # fingers' contact direction: the distal-most touching capsule of each finger
    dirs = []
    for k in FINGER_CHAINS:
        t = [g for g in _descendant_geoms(m, f"mcp{k}_flexion") if _gap(m, d, g, cyl)[0] <= CONTACT_TOL]
        dirs.append(radial(_gap(m, d, max(t, key=lambda g: m.geom_bodyid[g]), cyl)[1]))
    fdir = np.mean(dirs, axis=0)
    fdir /= np.linalg.norm(fdir)
    # thumb: maximal opposition
    jid = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, n) for n in THUMB_JOINTS]
    adr = [m.jnt_qposadr[j] for j in jid]
    lo, hi = np.array([m.jnt_range[j][0] for j in jid]), np.array([m.jnt_range[j][1] for j in jid])
    thumb = _descendant_geoms(m, "cmc_flexion")
    tip = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, n) for n in THUMB_TIP_GEOMS]
    half = GLASS_HEIGHT / 2 - END_MARGIN

    def state(q):
        d.qpos[adr] = q
        mujoco.mj_kinematics(m, d)
        dmin = min(_gap(m, d, g, cyl)[0] for g in thumb)
        dt, p = min((_gap(m, d, g, cyl) for g in tip), key=lambda t: t[0])
        phi = np.degrees(np.arccos(np.clip(radial(p) @ fdir, -1, 1)))
        return dmin, dt, (p - C) @ ax, phi
    cands = []
    for q in itertools.product(*[np.linspace(a, b, grid) for a, b in zip(lo, hi)]):
        dmin, dt, axial, phi = state(np.array(q))
        if dmin >= -1e-3 and dt <= 0.005 and abs(axial) < half:
            cands.append((phi, np.array(q)))
    cands.sort(key=lambda c: -c[0])
    best = None
    cons = [{"type": "ineq", "fun": lambda q: state(q)[0]},
            {"type": "eq", "fun": lambda q: state(q)[1]},
            {"type": "ineq", "fun": lambda q: half - abs(state(q)[2])}]
    for _, q0 in cands[:10]:
        r = minimize(lambda q: -state(q)[3], q0, method="SLSQP", bounds=list(zip(lo, hi)), constraints=cons,
                     options=dict(maxiter=200, ftol=1e-6, eps=1e-4))
        s = state(r.x)
        if s[0] >= -2e-4 and abs(s[1]) <= 2e-4 and abs(s[2]) < half and (best is None or s[3] > best[1][3]):
            best = (r.x.copy(), s)
    if best is None:
        raise RuntimeError("no thumb posture touches the glass without penetrating it")
    d.qpos[adr] = best[0]
    mujoco.mj_kinematics(m, d)
    angles = {n: float(d.qpos[m.jnt_qposadr[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, n)]]) for n in HAND_JOINTS}
    contacts = []
    for g in range(m.ngeom):
        name = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g) or ""
        if not (m.geom_contype[g] and any(k in name for k in HAND_GEOM_KEYS)):
            continue
        gap, p = _gap(m, d, g, cyl)
        if gap > CONTACT_TOL:
            continue
        b = m.geom_bodyid[g]
        R, x = d.xmat[b].reshape(3, 3), d.xpos[b]
        contacts.append(dict(geom=name, body=mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, b),
                             point=(R.T @ (p - x)).tolist(), normal=(R.T @ radial(p)).tolist(), gap_mm=1000 * gap))
    lun = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "lunate")
    R, x = d.xmat[lun].reshape(3, 3), d.xpos[lun]
    return dict(angles=angles, contacts=contacts, glass_centre=(R.T @ (C - x)).tolist(), glass_axis=(R.T @ ax).tolist(),
                thumb_opposition_deg=float(best[1][3]), thumb_tip_axial_mm=float(1000 * best[1][2]))


@functools.lru_cache(maxsize=1)
def load_grasp():
    with open(GRASP_FILE) as f:
        return json.load(f)


def main():
    G = compute_grasp()
    with open(GRASP_FILE, "w") as f:
        json.dump(G, f, indent=1)
    print({k: round(float(np.degrees(v)), 1) for k, v in G["angles"].items()})
    print(len(G["contacts"]), "contacts:", [c["geom"] for c in G["contacts"]])
    print("thumb opposition", round(G["thumb_opposition_deg"], 1), "deg, tip", round(G["thumb_tip_axial_mm"], 1), "mm")


if __name__ == "__main__":
    main()
