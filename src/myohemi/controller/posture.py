"""
Posture prediction (controller step 3, decision.md 11): the static posture and the
muscle and trunk activations a seated MyoArm uses to hold the wrist at a target.

    minimise    sum_i a_i^2 + w * sum_i a_i / (1 - a_i)          (effort + force reserve)
    subject to  wrist(q) = target                                  (task)
                G(q)^T [ B(q) a + tau0(q) - g(q) ] = 0             (static equilibrium)
                0 <= a_i < 1

* a: activations of the 63 muscles and the 6 trunk torque actuators (all 0-1).
  The reserve term is Faity et al. 2024's penalty p = tau/(tau_max - tau) at the
  level of each actuator (a = tau / tau_max): it grows without bound as an actuator
  approaches its maximum. w is to be re-fitted on the healthy subjects.
* q: the independent coordinates INDEPENDENT (trunk at L5, shoulder, elbow,
  forearm), plus wrist flexion and deviation with free_wrist=True; MyoArm's 11
  shoulder-rhythm couplings are enforced exactly; fingers (and the wrist unless
  freed) pinned at 0 (no hand data).
* Optional task constraint (solve(upright=True)): the grip line, index to
  little-finger MCP, vertical with the index on top: the glass upright in a
  thumb-up grip. With the wrist pinned it can be infeasible (decision.md 11b).
* Passive trunk stiffness (McGill et al. 1994, models.seated.trunk_passive_torques)
  acts on the three trunk joints: without it twisting costs nothing in a static
  posture (gravity has no moment about the vertical axis). With a neck
  (seated_model(neck=True)) its hinge is an independent coordinate too, with two
  torque actuators and passive stiffness (Liu et al. 2025; decision.md 13).
* Equilibrium, in the independent coordinates (G = dq/dx maps them to all DOFs):
  muscle force is exactly linear in activation at a fixed posture (MuJoCo), so
  B a + tau0 is the actuator generalised force, tau0 the muscles' passive part;
  g = gravity (qfrc_bias at zero velocity). Wrist/finger DOFs are locked, so their
  equilibrium is carried by the lock.

Nested solution: for a fixed posture the activation problem is convex (separable
convex cost, linear equalities) and is solved exactly through its dual (one
multiplier per equilibrium equation, Newton's method); the posture is then
optimised over the wrist-target manifold (SLSQP) on that inner optimum, with the
inner optimum's gradient from the envelope theorem (no re-solves).
"""
from __future__ import annotations

import mujoco
import numpy as np
from scipy.optimize import minimize

from myohemi.models.seated import (NECK_ACTUATORS, NECK_JOINT, TRUNK_ACTUATORS, TRUNK_JOINTS,
                                   neck_passive_torque, trunk_passive_torques, wrist_passive_torques)

INDEPENDENT = ("trunk_forward_lean", "trunk_lateral_lean", "trunk_axial_rotation",
               "elv_angle", "shoulder_elv", "shoulder_rot", "elbow_flexion", "pro_sup")
PINNED = ("deviation", "flexion", "cmc_abduction", "cmc_flexion", "mp_flexion", "ip_flexion",
          "mcp2_flexion", "mcp2_abduction", "pm2_flexion", "md2_flexion",
          "mcp3_flexion", "mcp3_abduction", "pm3_flexion", "md3_flexion",
          "mcp4_flexion", "mcp4_abduction", "pm4_flexion", "md4_flexion",
          "mcp5_flexion", "mcp5_abduction", "pm5_flexion", "md5_flexion")
WRIST_SITES = ("Radius_marker_r", "Ulna_marker_r")      # styloids: the measured wrist (WRA/WRB)
WRIST_JOINTS = ("flexion", "deviation")
GRIP_BODIES = ("2proxph", "5proxph")     # index and little-finger MCP joints: the grip line
# Glass held in a power grasp (decision.md 13): axis parallel to the grip line, on the
# palmar side of the MCP-line midpoint at glass radius + palm skin (MyoArm's skin capsule
# radius around the third metacarpal). Radius: Drinking Task Assessment (Gothenburg 2024)
# glass, 6-7 cm diameter, 10 cm high.
GLASS_RADIUS = 0.0325
GLASS_HEIGHT = 0.10
GLASS_WATER = 1e-4                       # m^3: 1 dl, the DTA standard (MHH volume not reported)


def sip_tilt(radius=GLASS_RADIUS, height=GLASS_HEIGHT, water=GLASS_WATER):
    """Tilt from vertical (rad) at which the water surface reaches the rim of an upright
    cylindrical glass: tan(theta) = (height - water depth) / radius (water depth
    = volume / base area; valid while the water still covers the bottom). DTA glass: 65 deg."""
    depth = water / (np.pi * radius ** 2)
    return float(np.arctan2(height - depth, radius))
PALM_SKIN_GEOM = "3mcskin_coll_r"
HAND_PROXIMAL = "capitate"               # MCP-line midpoint minus this: the distal direction
A_MAX = 1.0 - 1e-6
RHO = 1e5            # cost per (Nm)^2 of unbalanced generalised force (reserve slack): 1 Nm costs 1e5
# Grip (decision.md 14): contact forces have no effort of their own (the muscles pay for them);
# this tiny cost per N^2 only keeps the inner problem's dual smooth (a numerical device, like the
# reserve slack; results are checked insensitive to it).
EPS_CONTACT = 1e-4
FRICTION_DIRECTIONS = 4   # friction cone as a pyramid: normal +- mu along two tangents
# Compliant contacts (decision.md 14): the contact problem for given commands (minimum elastic
# energy, OSQP) and the muscle problem for its contact states are iterated until the states
# settle. CONTACT_REG: relative regulariser making the contact energy strictly convex (each
# contact's 4 pyramid coefficients span only 3 force directions); CONTACT_ZERO (N): a pyramid
# coefficient this small is inactive; MAX_CONTACT_ITER: cap on the alternation.
CONTACT_REG = 1e-6
CONTACT_ZERO = 1e-7
MAX_CONTACT_ITER = 30
CONTACT_FORCE_TOL = 0.02     # N: contact normal forces settled
RES_OK = 1e-3                # Nm: equilibrium met (as solve()'s ok)
CONTACT_SLACK = 1e3          # contact problem: cost per (scaled equilibrium residual)^2; the pad energy
                             # is ~1e-3 per N^2, so the residual is ~1e-5 (1e6 made the rows ill-conditioned)


class Posture:
    """Kinematics, statics and the nested optimisation on a seated model."""

    def __init__(self, m, w=1.0, free_wrist=False, weights=None, trunk_passive=True, wrist_passive=False,
                 fixed=None, coupling=None, synergy=None, grasp=None, glass_load=0.0, friction=None,
                 compliance=None):
        """grasp: controller.grasp.load_grasp() -- the hand held at the grasp around the glass
        (finger and thumb joints fixed, their equilibrium kept) and the glass held through the
        grasp's contacts, with friction coefficient `friction` (effective: safety margin included);
        glass_load (kg) is then the glass's mass, carried by the contacts only (build the model
        without a glass point mass). decision.md 14.

        compliance: None (rigid contacts: the solver picks any contact forces inside the friction
        cones that balance the hand and the glass) or {"interval": i, "shear_ratio": r}: the
        finger pads and palm are elastic (normal stiffness grasp.contact_stiffness, Pérez-González
        et al. 2013, force interval i; tangential r x normal). For given commands the contact
        forces are then the ones a real hand would have: minimum elastic energy, hand joints and
        glass in equilibrium, forces inside the friction cones (each contact sticks, slips or
        opens accordingly); the commands are optimised knowing that (see _compliant_activations)."""
        self.m, self.d, self.w = m, mujoco.MjData(m), float(w)
        jid = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, n)
        self.has_neck = jid(NECK_JOINT) >= 0               # seated_model(neck=True)
        from myohemi.controller.grasp import GRASP_LOCKED, HAND_JOINTS
        held = tuple(j for j in HAND_JOINTS if j not in GRASP_LOCKED)
        self.names = (INDEPENDENT + ((NECK_JOINT,) if self.has_neck else ()) + (WRIST_JOINTS if free_wrist else ())
                      + (held if grasp else ()))
        self.pin_value = {}                                # pinned joints' angle (default 0)
        if grasp:
            if friction is None or friction <= 0:
                raise ValueError("a grasp needs a positive friction coefficient")
            fixed = {**{j: grasp["angles"][j] for j in held}, **(fixed or {})}
            self.pin_value = {jid(j): grasp["angles"][j] for j in GRASP_LOCKED}
        self._lam = None                                   # inner dual warm start (grip)
        self.ind = [jid(n) for n in self.names]
        if min(self.ind) < 0:
            raise KeyError("model lacks an independent coordinate (use models.seated)")
        self.qadr = np.array([m.jnt_qposadr[j] for j in self.ind])
        self.dadr = np.array([m.jnt_dofadr[j] for j in self.ind])
        self.lo = np.array([m.jnt_range[j][0] for j in self.ind])
        self.hi = np.array([m.jnt_range[j][1] for j in self.ind])
        for n, v in (fixed or {}).items():                # coordinates held at a value (rad)
            k = self.names.index(n)
            self.lo[k] = self.hi[k] = float(v)
        self.pinned = [jid(n) for n in PINNED if jid(n) >= 0 and n not in self.names]
        self.coupled = [(m.eq_obj1id[i], m.eq_obj2id[i], m.eq_data[i][:5].copy()) for i in range(m.neq)
                        if m.eq_type[i] == mujoco.mjtEq.mjEQ_JOINT and m.eq_active0[i]]
        self.muscles = np.where(m.actuator_dyntype == mujoco.mjtDyn.mjDYN_MUSCLE)[0]
        torque_act = {**TRUNK_ACTUATORS, **(NECK_ACTUATORS if self.has_neck else {})}
        self.trunk = np.array([mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_ACTUATOR, n) for n in torque_act])
        # optimisation order: muscles, then the torque actuators (trunk, then neck)
        self.act = np.r_[self.muscles, self.trunk]
        # per-actuator effort weights c (cost sum c_i [a_i^2 + w a_i/(1-a_i)]); ones = unweighted
        self.c = np.ones(len(self.act)) if weights is None else np.asarray(weights, float)
        if self.c.shape != (len(self.act),) or np.any(self.c <= 0):
            raise ValueError(f"weights must be {len(self.act)} positive values (muscles, trunk, neck)")
        self.sites = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SITE, s) for s in WRIST_SITES]
        # Coupling impairments (co-contraction, flexor synergy; impairment.coupling): the solver
        # chooses the voluntary command u, the muscles receive u + C u (decision.md 14); effort
        # is charged on the command. C is (nu, nu) over actuator ids; torque actuators uncoupled.
        # synergy: gains for impairment.synergy.PostureSynergy, recomputed at each posture. The
        # stages are chained as in MyoSuite (synergy order 60, then co-contraction 70): the
        # muscles receive (I + C_cc)(I + C_syn) u (decision.md 14).
        self.Mc0 = np.eye(len(self.act))
        if coupling is not None:
            self.Mc0 += np.asarray(coupling, float)[np.ix_(self.act, self.act)]
        self.Mc = self.Mc0.copy()
        self.synergy = None
        if synergy:
            from myohemi.impairment.synergy import PostureSynergy
            self.synergy = PostureSynergy(m, synergy)
        # passive tissue: McGill 1994 trunk and Liu 2025 neck stiffness (models.seated)
        self.trunk_passive = trunk_passive
        self.wrist_passive = bool(wrist_passive and free_wrist)    # Formica 2012 (models.seated)
        self.passive_joints = (TRUNK_JOINTS + ((NECK_JOINT,) if self.has_neck else ())
                               + (WRIST_JOINTS if self.wrist_passive else ()))
        self.passive_dofs = np.array([m.jnt_dofadr[jid(n)] for n in self.passive_joints])
        # passive load is charged like the actuators acting in the same direction (decision.md
        # 11c): cost tau^2 / D. Torque actuator: c (tau/tau_max)^2, D = tau_max^2 / c. Wrist
        # (no single actuator): the minimum-effort cost of producing tau with the muscles that
        # act that way, D = sum b_i^2 / c_i (b_i: their torque per unit activation, neutral pose).
        nm = len(self.muscles)
        self._pas_charge = []
        for j in self.passive_joints:
            pair = {}
            for k, (name, (joint, sign)) in enumerate(torque_act.items()):
                if joint == j:
                    pair[sign] = abs(m.actuator_gear[self.trunk[k], 0]) ** 2 / self.c[nm + k]
            self._pas_charge.append(pair)
        self.passive_ind = [self.names.index(n) for n in self.passive_joints]
        self.passive_qadr = np.array([m.jnt_qposadr[jid(n)] for n in self.passive_joints])
        if self.wrist_passive:
            B0, _ = self.statics(np.zeros(len(self.names)))
            for j in WRIST_JOINTS:
                b = B0[self.names.index(j), :nm]
                self._pas_charge[self.passive_joints.index(j)] = {
                    s: float(np.sum(b[s * b > 0] ** 2 / self.c[:nm][s * b > 0])) for s in (1, -1)}
        self.grip = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, b) for b in GRIP_BODIES]
        self.mouth = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SITE, "mouth")
        self.hand_prox = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, HAND_PROXIMAL)
        self.palm_skin = float(m.geom_size[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, PALM_SKIN_GEOM), 0])
        # grip contacts: (body, point, normal) in body frames; glass centre / axis in the lunate frame
        self.contacts = []
        self.n_beta = 0
        if grasp:
            bid = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, n)
            self.contacts = [(bid(c["body"]), np.array(c["point"]), np.array(c["normal"])) for c in grasp["contacts"]]
            self.lunate = bid("lunate")
            self.glass_c, self.glass_u = np.array(grasp["glass_centre"]), np.array(grasp["glass_axis"])
            self.friction, self.glass_load = float(friction), float(glass_load)
            self.n_beta = FRICTION_DIRECTIONS * len(self.contacts)
        self.compliant = bool(grasp and compliance)
        self.contact_iterations = 0
        if self.compliant:
            from myohemi.controller.grasp import contact_stiffness
            self.kn = np.array([contact_stiffness(c["body"], compliance.get("interval", 1)) for c in grasp["contacts"]])
            self.kt = compliance.get("shear_ratio", 1.0) * self.kn
            hand = set(held)
            self.hg_rows = np.r_[[i for i, n in enumerate(self.names) if n in hand],
                                 len(self.names) + np.arange(6)].astype(int)       # hand joints, glass
            self.arm_rows = np.array([i for i, n in enumerate(self.names) if n not in hand], int)
            self._Z = None                                 # inactive pyramid coefficients (contact states)

    # ------------------------------------------------------------ kinematics
    def set(self, x):
        m, d = self.m, self.d
        d.qpos[:] = m.qpos0
        d.qpos[self.qadr] = x
        for j in self.pinned:
            d.qpos[m.jnt_qposadr[j]] = self.pin_value.get(j, 0.0)
        for j1, j2, c in self.coupled:
            q2 = d.qpos[m.jnt_qposadr[j2]] - m.qpos0[m.jnt_qposadr[j2]]
            d.qpos[m.jnt_qposadr[j1]] = m.qpos0[m.jnt_qposadr[j1]] + np.polyval(c[::-1], q2)
        d.qvel[:] = 0.0

    def G(self, x):
        """(nv, n_ind) map from independent coordinates to all DOF velocities."""
        m = self.m
        A = np.zeros((m.nv, len(self.ind)))
        A[self.dadr, np.arange(len(self.ind))] = 1.0
        col = {j: k for k, j in enumerate(self.ind)}
        for j1, j2, c in self.coupled:
            if j2 in col:
                q2 = x[col[j2]]
                A[m.jnt_dofadr[j1], col[j2]] = sum(i * c[i] * q2 ** (i - 1) for i in range(1, 5))
        return A

    def wrist(self, x):
        self.set(x)
        mujoco.mj_kinematics(self.m, self.d)
        return self.d.site_xpos[self.sites].mean(axis=0).copy()

    def wrist_jac(self, x):
        self.set(x)
        mujoco.mj_kinematics(self.m, self.d)
        mujoco.mj_comPos(self.m, self.d)
        J = np.zeros((3, self.m.nv))
        for s in self.sites:
            Js = np.zeros((3, self.m.nv))
            mujoco.mj_jacSite(self.m, self.d, Js, None, s)
            J += Js / len(self.sites)
        return J @ self.G(x)

    def grip_axis(self, x):
        """Unit vector little-finger MCP -> index MCP (vertical up = thumb-up grip, glass upright)."""
        self.set(x)
        mujoco.mj_kinematics(self.m, self.d)
        v = self.d.xpos[self.grip[0]] - self.d.xpos[self.grip[1]]
        return v / np.linalg.norm(v)

    def grip_axis_jac(self, x):
        self.set(x)
        mujoco.mj_kinematics(self.m, self.d)
        mujoco.mj_comPos(self.m, self.d)
        Js = []
        for b in self.grip:
            J = np.zeros((3, self.m.nv))
            mujoco.mj_jac(self.m, self.d, J, None, self.d.xpos[b], b)
            Js.append(J)
        v = self.d.xpos[self.grip[0]] - self.d.xpos[self.grip[1]]
        n = np.linalg.norm(v)
        u = v / n
        return (np.eye(3) - np.outer(u, u)) / n @ (Js[0] - Js[1]) @ self.G(x)

    def glass_axis(self, x, radius=GLASS_RADIUS):
        """(point on the glass axis at the MCP-line midpoint, unit axis = grip line) at posture x.
        Palmar direction = grip line x distal direction (checked: finger flexion moves the
        fingertips that way)."""
        self.set(x)
        mujoco.mj_kinematics(self.m, self.d)
        p2, p5 = self.d.xpos[self.grip[0]], self.d.xpos[self.grip[1]]
        u = (p2 - p5) / np.linalg.norm(p2 - p5)
        mid = 0.5 * (p2 + p5)
        dist = mid - self.d.xpos[self.hand_prox]
        dist -= (dist @ u) * u
        n = np.cross(u, dist / np.linalg.norm(dist))
        return mid + n * (radius + self.palm_skin), u

    def rim_point(self, x, h, radius=GLASS_RADIUS):
        """Lowest point of the rim (where the water reaches the lips) of the glass held at
        posture x, its rim h above the MCP-line level along the axis; and the axis."""
        A, u = self.glass_axis(x, radius)
        down = np.array([0.0, 0.0, -1.0]) - (-u[2]) * u      # straight down, perpendicular to the axis
        return A + u * h + radius * down / np.linalg.norm(down), u

    def rim(self, x, h, tilt, radius=GLASS_RADIUS):
        """Sip residuals (all 0 at a valid sip): lowest rim point - lips (3, m) and
        cos(axis angle from vertical) - cos(tilt); and the axis' Y component (>= 0: the top
        of the glass tilted back toward the face)."""
        C, u = self.rim_point(x, h, radius)
        return np.r_[C - self.d.site_xpos[self.mouth], u[2] - np.cos(tilt)], u[1]

    def _fd_jac(self, f, x, eps=1e-6):
        return np.array([(f(x + e * eps) - f(x - e * eps)) / (2 * eps) for e in np.eye(len(x))]).T

    # ---------------------------------------------------------------- statics
    def statics(self, x):
        """Equilibrium as A a = c in the independent coordinates. With compliant contacts: the
        muscle problem for the current contact states (_piece)."""
        if self.compliant and self._Z is not None:
            return self._piece(*self._rigid_statics(x), self._Z)
        return self._rigid_statics(x)

    def _rigid_statics(self, x):
        m, d = self.m, self.d
        self.set(x)
        d.act[:] = 0.0
        d.ctrl[:] = 0.0
        mujoco.mj_forward(m, d)
        tau0 = d.qfrc_actuator.copy()                   # muscles' passive force
        if self.trunk_passive:                         # trunk (and neck) tissues' passive moment
            tau0[self.passive_dofs] += self.passive_torques(d.qpos[self.passive_qadr])
        grav = d.qfrc_bias.copy()                       # zero velocity: gravity only
        F0 = d.actuator_force.copy()
        if self.synergy is not None:                   # posture-dependent abduction weights
            self.Mc = self.Mc0 @ (np.eye(len(self.act)) + self.synergy.matrix(d)[np.ix_(self.act, self.act)])
        R = np.zeros((m.nu, m.nv))
        mujoco.mju_sparse2dense(R, d.actuator_moment, d.moment_rownnz, d.moment_rowadr, d.moment_colind)
        d.act[:] = 1.0
        d.ctrl[self.trunk] = 1.0
        mujoco.mj_forward(m, d)
        dF = d.actuator_force - F0                     # force per unit activation
        B = (R[self.act].T * dF[self.act]) @ self.Mc   # (nv, n_act), per unit of command
        Gx = self.G(x)
        if not self.contacts:
            return Gx.T @ B, Gx.T @ (grav - tau0)
        # grip: contact force on the hand = sum_j beta_j g_j (pyramid generators); the glass is in
        # equilibrium under -sum of them and its weight (moments about its centre)
        mujoco.mj_kinematics(m, d)
        mujoco.mj_comPos(m, d)
        gens, pts = self.contact_generators()
        Jc = np.zeros((m.nv, self.n_beta))
        for k, (b, _, _) in enumerate(self.contacts):
            J = np.zeros((3, m.nv))
            mujoco.mj_jac(m, d, J, None, pts[k], b)
            sl = slice(FRICTION_DIRECTIONS * k, FRICTION_DIRECTIONS * (k + 1))
            Jc[:, sl] = J.T @ gens[k].T
        C = d.xpos[self.lunate] + d.xmat[self.lunate].reshape(3, 3) @ self.glass_c
        Wf = -np.concatenate(gens, axis=0).T                                     # (3, n_beta)
        Wm = -np.stack([np.cross(pts[k] - C, g) for k in range(len(pts)) for g in gens[k]], axis=1)
        if self.compliant:                             # contact energy 1/2 beta^T H beta
            H = np.zeros((self.n_beta, self.n_beta))
            for k, g in enumerate(gens):
                nw = g.mean(axis=0)
                nw /= np.linalg.norm(nw)
                P = np.outer(nw, nw)
                Ck = P / self.kn[k] + (np.eye(3) - P) / self.kt[k]
                sl = slice(FRICTION_DIRECTIONS * k, FRICTION_DIRECTIONS * (k + 1))
                H[sl, sl] = g @ Ck @ g.T
            self._H = H + CONTACT_REG * np.mean(np.diag(H)) * np.eye(self.n_beta)
        top = np.hstack([Gx.T @ B, Gx.T @ Jc])
        bottom = np.hstack([np.zeros((6, B.shape[1])), np.vstack([Wf, Wm])])
        weight = self.glass_load * m.opt.gravity
        return np.vstack([top, bottom]), np.r_[Gx.T @ (grav - tau0), -weight, np.zeros(3)]

    def contact_generators(self):
        """World contact points and, per contact, the (FRICTION_DIRECTIONS, 3) pyramid generators
        n +- mu t1, n +- mu t2 (t1 along the glass axis, t2 = n x t1), at the current kinematics."""
        d = self.d
        u = d.xmat[self.lunate].reshape(3, 3) @ self.glass_u
        gens, pts = [], []
        for b, p, n in self.contacts:
            R = d.xmat[b].reshape(3, 3)
            nw = R @ n
            t1 = u - (u @ nw) * nw
            t1 /= np.linalg.norm(t1)
            t2 = np.cross(nw, t1)
            mu = self.friction
            gens.append(np.array([nw + mu * t1, nw - mu * t1, nw + mu * t2, nw - mu * t2]))
            pts.append(d.xpos[b] + R @ p)
        return gens, pts

    # ------------------------------------------------------------- inner (convex)
    def _a_of_s(self, s):
        """argmin_a c f(a) - s a,  f(a) = a^2 + w a/(1-a), on [0, 1): c f'(a) = s, f'(a) = 2a + w/(1-a)^2."""
        w = self.w
        s = s / self.c
        a = np.zeros_like(s)
        on = s > w                                     # f'(0) = w
        if np.any(on):
            lo, hi = np.zeros(on.sum()), np.full(on.sum(), A_MAX)
            ss = s[on]
            for _ in range(60):                        # bisection: f' is increasing
                mid = 0.5 * (lo + hi)
                up = 2 * mid + w / (1 - mid) ** 2 > ss
                hi = np.where(up, mid, hi)
                lo = np.where(up, lo, mid)
            a[on] = 0.5 * (lo + hi)
        return a

    def drive(self, u, x=None):
        """Activations the muscles receive for command u (u + C u; = u without coupling), at
        posture x (needed with a posture-dependent synergy; default: the last statics)."""
        if x is not None and self.synergy is not None:
            self.statics(x)
        return self.Mc @ u

    def cost_of(self, a):
        return float(np.sum(self.c * (a ** 2 + self.w * a / (1.0 - a))))

    def activations(self, x, statics=None):
        """Optimal activations at posture x. Returns (a, cost, residual Nm, multipliers)."""
        if self.compliant:
            return self._compliant_activations(x)
        return self._activations_fixed(x, statics)

    # ------------------------------------------------- compliant contacts (decision.md 14)
    def _lower(self, Ar, cr, u):
        """The contact problem at commands u: min 1/2 beta^T H beta (elastic energy of the pads)
        s.t. hand-joint and glass equilibrium, beta >= 0 (friction pyramids). Returns the boolean
        mask of inactive coefficients.

        Equilibrium is enforced by a heavily penalised residual (CONTACT_SLACK, rows scaled as in
        the inner problem), as the reserve slack: the commands come from the muscle problem, whose
        own slack leaves ~1e-6 residuals, and the feasible set is thin there (exact rows were often
        infeasible). min 1/2 |R beta|^2 + 1/2 CONTACT_SLACK |E beta - e|^2, beta >= 0 (H = R^T R) is
        a nonnegative least-squares problem: solved exactly by an active-set method (scipy nnls),
        which returns true zeros (OSQP did not reach the needed accuracy)."""
        from scipy.optimize import nnls
        na = len(self.act)
        E, e = Ar[self.hg_rows, na:], cr[self.hg_rows] - Ar[self.hg_rows, :na] @ u
        sc = 1.0 / np.maximum(np.linalg.norm(E, axis=1), 1e-12)
        E, e = E * sc[:, None], e * sc
        R = np.linalg.cholesky(self._H).T
        w = np.sqrt(CONTACT_SLACK)
        beta, _ = nnls(np.vstack([R, w * E]), np.r_[np.zeros(self.n_beta), w * e], maxiter=50 * self.n_beta)
        self._lower_beta, self._lower_slack = beta, (E @ beta - e) / sc
        return beta <= CONTACT_ZERO

    def _piece(self, Ar, cr, Z):
        """Muscle problem for contact states Z (inactive coefficients), unknowns (u, t >= 0).

        For Z fixed, the contact problem (_lower, same row scaling) has the unique solution
        beta_f = M e, M = (H_ff + rho E_f^T E_f)^-1 rho E_f^T, linear in the hand-joint and glass
        loads e = e0 - A_u u. Rows: arm equilibrium with these contact forces; the hand-joint and
        glass equilibrium E_f beta_f = e (exact where active contacts reach; where none does, e.g.
        a finger with no active contact, the muscles alone must balance it); and the states'
        validity as rows g(u) - t = 0, t >= 0: beta_f >= 0 and the inactive coefficients'
        multipliers nu_Z = H_Zf beta_f + rho E_Z^T (E_f beta_f - e) >= 0 (scaled to N by the
        median normal stiffness). The same penalised form as _lower, so its states are consistent
        with these rows (a projected exact form was not: its pieces excluded the commands they
        came from)."""
        na = len(self.act)
        hg, arm = self.hg_rows, self.arm_rows
        sc = 1.0 / np.maximum(np.linalg.norm(Ar[hg, na:], axis=1), 1e-12)
        E = Ar[hg, na:] * sc[:, None]
        Au, e0 = Ar[hg, :na] * sc[:, None], cr[hg] * sc
        f = ~Z
        rho = CONTACT_SLACK
        H = self._H
        Ef = E[:, f]
        I = np.eye(len(hg))
        M = np.linalg.solve(H[np.ix_(f, f)] + rho * Ef.T @ Ef, rho * Ef.T)
        Nz = (H[np.ix_(Z, f)] @ M + rho * E[:, Z].T @ (Ef @ M - I)) * np.median(self.kn)
        Ab = Ar[arm, na:][:, f]
        A_arm = Ar[arm, :na] - Ab @ M @ Au
        c_arm = cr[arm] - Ab @ M @ e0
        R = (Ef @ M - I) / sc[:, None]                 # hand / glass residual, original units
        G = np.vstack([-M @ Au, -Nz @ Au])             # g(u) = G u + g0 >= 0
        g0 = np.r_[M @ e0, Nz @ e0]
        gn = np.maximum(np.linalg.norm(G, axis=1), 1e-12)   # unit rows: the reserve slack's weight grows
        G, g0 = G / gn[:, None], g0 / gn                    # with the row norm (ill-conditioned dual)
        ni = len(G)
        A = np.vstack([np.hstack([A_arm, np.zeros((len(arm), ni))]),
                       np.hstack([-R @ Au, np.zeros((len(hg), ni))]),
                       np.hstack([G, -np.eye(ni)])])
        c = np.r_[c_arm, -R @ e0, -g0]
        self._piece_map = (f, M, Au, e0)
        return A, c

    def _contact_beta(self, u):
        f, M, Au, e0 = self._piece_map
        beta = np.zeros(self.n_beta)
        beta[f] = M @ (e0 - Au @ u)
        return beta

    def _compliant_activations(self, x):
        """Alternate the contact problem (_lower, at the current commands) and the muscle problem
        for its contact states (_piece). First call: commands from the rigid-contact solution;
        later calls start from the previous posture's states. Stops when the contact normal forces
        change by less than CONTACT_FORCE_TOL with the equilibrium met (RES_OK), or the states
        repeat; near-zero contact forces make neighbouring states nearly equivalent (a light
        healthy grip flipped states for 30 iterations at cost differences of 1e-4), so the forces,
        not the exact states, decide. Not settled after MAX_CONTACT_ITER: the iterate with the
        smallest residual is kept (contact_iterations = MAX_CONTACT_ITER + 1)."""
        Ar, cr = self._rigid_statics(x)
        if self._Z is None:
            a, *_ = self._activations_fixed(x, (Ar, cr))
            self._lam = None
            Z = self._lower(Ar, cr, a)
            self._Z = Z if Z is not None else np.zeros(self.n_beta, bool)
        seen, best, prevN = set(), None, None
        for it in range(MAX_CONTACT_ITER):
            A, c = self._piece(Ar, cr, self._Z)
            out = self._activations_fixed(x, (A, c))
            beta = self._contact_beta(out[0])
            N = beta.reshape(-1, FRICTION_DIRECTIONS).sum(axis=1)
            snap = dict(out=out, Z=self._Z.copy(), map=self._piece_map, z=self._z, st=self._statics_used, beta=beta)
            if best is None or out[2] < best["out"][2]:
                best = snap
            if out[2] < RES_OK and prevN is not None and np.max(np.abs(N - prevN)) < CONTACT_FORCE_TOL:
                break
            prevN = N
            Z = self._lower(Ar, cr, out[0])
            if Z is None or np.array_equal(Z, self._Z) or Z.tobytes() in seen:
                break
            seen.add(self._Z.tobytes())
            self._Z = Z
        else:
            snap = best
            it = MAX_CONTACT_ITER
        self.contact_iterations = it + 1
        self._Z, self._piece_map, self._z, self._statics_used = snap["Z"], snap["map"], snap["z"], snap["st"]
        self.contact_beta = snap["beta"]
        return snap["out"]

    def _activations_fixed(self, x, statics=None):
        """Inner problem for given statics (A, c): optimal commands. Returns (a, cost, residual
        Nm, multipliers).

        Maximises the concave dual over the multipliers (one per equilibrium
        equation) with L-BFGS; a(lambda) is the closed minimiser of the separable
        Lagrangian. (A plain Newton on the dual stalled when the active actuator of
        an antagonist pair, e.g. trunk flexor/extensor, had to switch.) Checked
        against a primal SLSQP solve: same optimum to 1e-6.
        """
        A0, c0 = self.statics(x) if statics is None else statics
        # Row scaling: equations range from ~0.3 Nm (wrist) to ~300 Nm (trunk); dividing
        # each by its row norm gives the same solution set and a well-conditioned dual.
        scale = 1.0 / np.maximum(np.linalg.norm(A0, axis=1), 1e-12)
        A, c = A0 * scale[:, None], c0 * scale
        # Reserve slack (OpenSim's remedy for infeasible static optimisation): A a + s = c with
        # cost RHO * s_unscaled^2, so every posture has a finite, smooth cost and the outer
        # search is not stranded on an infeasible plateau. In scaled units the slack cost is
        # rho_k s_k^2 with rho_k = RHO / scale_k^2, minimised at s_k = lam_k / (2 rho_k).
        rho = RHO / scale ** 2

        na = len(self.act)

        def primal(lam):
            s = A.T @ lam
            a = self._a_of_s(s[:na])
            beta = np.maximum(s[na:], 0.0) / (2 * EPS_CONTACT)      # contact forces (grip)
            return np.r_[a, beta]

        def neg_dual(lam):
            z = primal(lam)
            sl = lam / (2 * rho)
            beta = z[na:]
            D = self.cost_of(z[:na]) + EPS_CONTACT * beta @ beta + rho @ sl ** 2 - lam @ (A @ z + sl - c)
            return -D, -(c - A @ z - sl)
        if not self.contacts:
            r = minimize(neg_dual, np.zeros(len(c)), jac=True, method="L-BFGS-B",
                         options={"maxiter": 5000, "gtol": 1e-10, "ftol": 1e-15})
        else:
            # contact forces make the dual stiff (curvature 1/(2 EPS_CONTACT) along them): Newton on
            # the dual with its exact (generalised) Hessian and a backtracking line search, warm
            # started from the last posture's multipliers; if it does not converge, L-BFGS from
            # where it stopped.
            lam0 = self._lam / scale if self._lam is not None and len(self._lam) == len(c) else np.zeros(len(c))
            lam_opt, converged = self._dual_newton(neg_dual, primal, A, rho, lam0, na)
            if not converged:
                r = minimize(neg_dual, lam_opt, jac=True, method="L-BFGS-B",
                             options={"maxiter": 20000, "maxcor": 50, "gtol": 1e-12, "ftol": 1e-16})
                lam_opt = r.x
            r = type("R", (), {"x": lam_opt})
        z = primal(r.x)
        a, self.beta = z[:na], z[na:]
        sl = r.x / (2 * rho)
        res = float(np.linalg.norm(c0 - A0 @ z))
        lam = r.x * scale                              # multipliers of the unscaled equations
        if self.contacts:
            self._lam = lam
        self._z, self._statics_used = z, (A0, c0)
        return a, self.cost_of(a) + EPS_CONTACT * float(self.beta @ self.beta) + float(rho @ sl ** 2), res, lam

    NEWTON_TOL = 1e-9           # max |dual gradient| (scaled equilibrium violation) at convergence

    def _dual_newton(self, neg_dual, primal, A, rho, lam, na, maxiter=100):
        """Minimise the (convex, piecewise-smooth) negative dual by Newton steps. Hessian:
        A diag(dz/ds) A^T + diag(1/(2 rho)), with da/ds = 1/(c f''(a)) for active muscles
        (f'' = 2 + 2w/(1-a)^3), 1/(2 EPS_CONTACT) for active contact coefficients, 0 otherwise.
        Returns (multipliers, converged)."""
        w = self.w
        f, g = neg_dual(lam)
        for _ in range(maxiter):
            if np.max(np.abs(g)) < self.NEWTON_TOL:
                return lam, True
            z = primal(lam)
            a = z[:na]
            dz = np.zeros(len(z))
            on = a > 0
            dz[:na][on] = 1.0 / (self.c[on] * (2.0 + 2.0 * w / (1.0 - a[on]) ** 3))
            dz[na:][z[na:] > 0] = 1.0 / (2 * EPS_CONTACT)
            H = (A * dz) @ A.T + np.diag(1.0 / (2 * rho))
            step = -np.linalg.solve(H, g)
            slope = g @ step
            t = 1.0
            for _ in range(40):
                fn, gn = neg_dual(lam + t * step)
                if fn <= f + 1e-4 * t * slope:
                    break
                t *= 0.5
            else:
                return lam, False
            lam, f, g = lam + t * step, fn, gn
        return lam, bool(np.max(np.abs(g)) < self.NEWTON_TOL)

    def contact_normals(self):
        """Normal force (N) at each grasp contact after the last activations()."""
        if not self.contacts:
            return np.zeros(0)
        beta = self.contact_beta if self.compliant else self.beta
        return beta.reshape(-1, FRICTION_DIRECTIONS).sum(axis=1)

    def passive_torques(self, q):
        """Passive tissue torques (Nm) on self.passive_joints at their angles q (rad)."""
        tau = [trunk_passive_torques(*q[:3])]
        k = 3
        if self.has_neck:
            tau.append([neck_passive_torque(q[k])])
            k += 1
        if self.wrist_passive:
            tau.append(wrist_passive_torques(q[k], q[k + 1]))
        return np.concatenate(tau)

    def passive_load_cost(self, x):
        """Cost of the passive trunk moments, charged like the trunk actuator acting in the
        same direction: sum c_d (|tau_passive| / tau_max,d)^2. Without it the cheapest
        posture can 'hang' the trunk on its passive tissues (a 30 deg sideways lean with
        the whole gravity load on passive stiffness and none on muscle)."""
        if not self.trunk_passive:
            return 0.0
        tau = self.passive_torques(np.array([x[i] for i in self.passive_ind]))
        J = 0.0
        for t, pair in zip(tau, self._pas_charge):
            if t != 0.0:
                J += t ** 2 / pair[1 if t > 0 else -1]
        return float(J)

    def cost_and_grad(self, x, h=1e-6):
        """Optimal inner cost J*(x) and its gradient (envelope theorem:
        dJ*/dx = -lambda^T (dA/dx a* - dc/dx); only the statics are differentiated)."""
        a, cost, res, lam = self.activations(x)
        (A, c), z = self._statics_used, self._z
        g = np.zeros(len(x))
        for k in range(len(x)):
            if self.lo[k] == self.hi[k]:               # held coordinate: never moves
                continue
            xp = x.copy()
            xp[k] += h
            Ap, cp = self.statics(xp)
            g[k] = -lam @ ((Ap - A) @ z - (cp - c)) / h
        Jp = self.passive_load_cost(x)
        for i in self.passive_ind:
            xp = x.copy()
            xp[i] += h
            g[i] += (self.passive_load_cost(xp) - Jp) / h
        return cost + Jp, g, res

    # ---------------------------------------------------------- outer (posture)
    def solve(self, target, x0, upright=False, sagittal=False, tol_mm=0.5, tol_deg=1.0, maxiter=300,
              infeasible_cost=1e4, rim_height=None, tilt=None):
        """Optimal posture holding the wrist at `target` (world, m), starting from x0.

        upright: also keep the grip line (index to little-finger MCP) vertical,
        index on top: the glass upright in a thumb-up grip (a task constraint).
        sagittal: only forbid sideways tilt of the grip line (its X component 0,
        index on top): the glass may tilt toward the face, by an amount the cost
        decides (drinking).
        rim_height (m): instead of a wrist target (target ignored), a sip: the glass held
        in the hand (rim rim_height above the MCP line along its axis) tilted `tilt` rad
        from vertical (default sip_tilt()) toward the face, its lowest rim point at the
        lips (needs the "mouth" site; use with sagittal=True).
        """
        target = np.asarray(target, float)

        def J(x):
            cost, g, res = self.cost_and_grad(x)          # includes the reserve-slack cost
            return cost, g
        if rim_height is None:
            cons = [{"type": "eq", "fun": lambda x: self.wrist(x) - target, "jac": lambda x: self.wrist_jac(x)}]
        else:
            tilt = sip_tilt() if tilt is None else tilt
            eq = lambda x: self.rim(x, rim_height, tilt)[0]
            side = lambda x: np.array([self.rim(x, rim_height, tilt)[1]])
            cons = [{"type": "eq", "fun": eq, "jac": lambda x: self._fd_jac(eq, x)},
                    {"type": "ineq", "fun": side, "jac": lambda x: self._fd_jac(side, x)}]
        if upright or sagittal:
            k = slice(0, 2) if upright else slice(0, 1)
            cons += [{"type": "eq", "fun": lambda x: self.grip_axis(x)[k], "jac": lambda x: self.grip_axis_jac(x)[k]},
                     {"type": "ineq", "fun": lambda x: self.grip_axis(x)[2:], "jac": lambda x: self.grip_axis_jac(x)[2:]}]
        r = minimize(J, np.clip(x0, self.lo, self.hi), jac=True, method="SLSQP", constraints=cons,
                     bounds=list(zip(self.lo, self.hi)), options={"maxiter": maxiter, "ftol": 1e-10})
        x = r.x
        a, cost, res, lam = self.activations(x)
        contact_normal = self.contact_normals()
        cost += self.passive_load_cost(x)
        wrist = self.wrist(x)
        if rim_height is None:
            err_mm = 1000 * np.linalg.norm(wrist - target)
        else:
            e, side = self.rim(x, rim_height, tilt)
            err_mm = 1000 * np.linalg.norm(e[:3]) + (0.0 if side >= -1e-6 and abs(e[3]) < 1e-4 else np.inf)
        tilt = float(np.degrees(np.arccos(np.clip(self.grip_axis(x)[2], -1, 1))))
        side = float(np.degrees(np.arcsin(np.clip(abs(self.grip_axis(x)[0]), 0, 1))))
        ok = err_mm < tol_mm and res < 1e-3 and (not upright or tilt < tol_deg) and (not sagittal or side < tol_deg)
        return dict(x=x, a=a, cost=cost, equilibrium_residual=res, wrist_error_mm=err_mm, wrist=wrist, grip_tilt_deg=tilt,
                    grip_side_tilt_deg=side, contact_normal=contact_normal,
                    ok=bool(ok), message=r.message, nit=r.nit, names=self.names)
