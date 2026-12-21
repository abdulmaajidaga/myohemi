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
* Exoskeleton assistance (Posture(assist=...), bench.assist): joint torques tau_a(q) enter as an
  external generalised force beside the actuators, G^T [ B a + tau0 + tau_a - g ] = 0, evaluated
  at every posture (so also in the outer gradient's finite differences); the patient re-chooses
  posture and drive given it.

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
# Saturating flexor synergy (bench sensitivity mode, Posture(synergy_mode="saturating")): drive
# g * min(e / e_s, 1). Free fit to Ellis et al. 2007's dual task with cohort-consistent elbow
# strength (extension/flexion 0.63; decision.md 14, 'Criterion correction and the saturating-synergy
# fit'). Not the core model: the linear synergy is. Contradicted by Ellis et al. 2017 (decision.md
# §15): kept for sensitivity runs only, never a default.
SATURATING_G, SATURATING_E_S = 0.60, 0.10
FRICTION_DIRECTIONS = 4   # friction cone as a pyramid: normal +- mu along two tangents


class Posture:
    """Kinematics, statics and the nested optimisation on a seated model."""

    def __init__(self, m, w=1.0, free_wrist=False, weights=None, trunk_passive=True, wrist_passive=False,
                 fixed=None, coupling=None, synergy=None, grasp=None, glass_load=0.0, friction=None, assist=None,
                 synergy_mode="linear", synergy_params=None, drive_cap=False, synergy_axis="elevation",
                 reserve="core", reserve_eps=0.01, passive_cost="quadratic", moment_arm_scale=None,
                 effort_on="command"):
        """Review R3 sensitivities (decision.md 18; defaults = the core model, bit-identical):
        synergy_axis: trigger axis of the posture-dependent synergy (PostureSynergy(axis=...)):
        "elevation" (core) or "anterior" (the superseded thorax-anterior axis).
        reserve: activation cost f(u) = u^2 + w r(u): "core" r = u/(1-u) (slope w at u = 0);
        "zero_slope" r = u^2/(1-u); "smooth" r = (sqrt(u^2 + eps^2) - eps)/(1-u), eps = reserve_eps.
        passive_cost: price of the passive trunk / neck moments: "quadratic" (core, c (tau/tau_max)^2,
        zero slope at 0) or "active" (c f(|tau|/tau_max), as the torque actuator acting that way).
        moment_arm_scale: {(actuator, joint): factor} on that muscle's moment arm about that joint in
        the statics (its active and passive moment; its length, hence its force, unchanged).
        effort_on: "command" (core: effort charged on the voluntary command u) or "drive" (charged on the
        activation each muscle receives, a = Mc u, with u >= 0 kept as a constraint; _inner_drive).

        drive_cap: constrain the drive each muscle receives through the coupling chain to at most
        1 (Mc u <= 1, muscle rows with off-diagonal coupling), as a constraint of the inner problem
        (decision.md 15 'Received drive <= 1'). The uncapped optimum is computed first; only if it
        violates the cap is the problem re-solved with the constraint, so where the cap is inactive
        the results are bit-identical to drive_cap=False (the uncapped optimum is then also the
        capped one). Linear synergy / plain coupling and the point-mass glass only.

        synergy_mode: form of the flexor synergy (with synergy=gains). "linear" (default, the core
        model): involuntary drive k * e on the targets, e the abduction effort (PostureSynergy);
        results bit-identical to the code without this option. "saturating" (bench sensitivity
        mode, decision.md 14 'Criterion correction and the saturating-synergy fit'): drive
        K = g * min(e / e_s, 1) on the same targets (the gains dict only selects the groups, those
        with gain > 0; the amplitude is g), synergy_params = {"g": SATURATING_G, "e_s":
        SATURATING_E_S} by default. See _saturating_fixed_point.

        assist: an exoskeleton assistance law (bench.assist), a callable assist(P, x) ->
        {joint name: torque (Nm)} evaluated at every posture x the statics see (see assist_force).
        None (default): no assistance, results bit-identical to the code without this option.

        grasp: controller.grasp.load_grasp() -- the hand held at the grasp around the glass
        (finger and thumb joints fixed, their equilibrium kept) and the glass held through the
        grasp's contacts, with friction coefficient `friction` (effective: safety margin included);
        glass_load (kg) is then the glass's mass, carried by the contacts only (build the model
        without a glass point mass). decision.md 14."""
        self.m, self.d, self.w = m, mujoco.MjData(m), float(w)
        self.assist = assist
        self._assist_dofs = {}                             # joint name -> dof address (validated)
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
            self.synergy = PostureSynergy(m, synergy, axis=synergy_axis)
        if reserve not in ("core", "zero_slope", "smooth"):
            raise ValueError(f"reserve must be 'core', 'zero_slope' or 'smooth', not {reserve!r}")
        if passive_cost not in ("quadratic", "active"):
            raise ValueError(f"passive_cost must be 'quadratic' or 'active', not {passive_cost!r}")
        if reserve != "core" and grasp:
            raise NotImplementedError("reserve variants written for the point-mass glass only")
        self.reserve, self.reserve_eps, self.passive_cost = reserve, float(reserve_eps), passive_cost
        if effort_on not in ("command", "drive"):
            raise ValueError(f"effort_on must be 'command' or 'drive', not {effort_on!r}")
        if effort_on == "drive" and (grasp or synergy_mode != "linear"):
            raise NotImplementedError("effort_on='drive' written for the linear synergy and the point-mass glass")
        self.effort_on, self._nu, self._Mi = effort_on, None, None
        self.moment_arm_scale = []                         # (actuator id, dof address, factor)
        for (act_name, joint), f in (moment_arm_scale or {}).items():
            i, j = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_ACTUATOR, act_name), jid(joint)
            if i < 0 or j < 0:
                raise KeyError(f"moment_arm_scale: unknown actuator or joint {(act_name, joint)!r}")
            self.moment_arm_scale.append((i, int(m.jnt_dofadr[j]), float(f)))
        if synergy_mode not in ("linear", "saturating"):
            raise ValueError(f"synergy_mode must be 'linear' or 'saturating', not {synergy_mode!r}")
        self.synergy_mode = synergy_mode
        self.drive_cap = bool(drive_cap)
        if self.drive_cap and (synergy_mode != "linear" or grasp):
            raise NotImplementedError("drive_cap written for the linear synergy and the point-mass glass")
        self._mu, self._cap_rows, self.cap_info = None, None, dict(active=0, max_drive_uncapped=None)
        self.sat = None                                    # saturating synergy: last fixed point
        if synergy_mode == "saturating":
            if self.synergy is None:
                raise ValueError("synergy_mode='saturating' needs synergy gains (the target groups)")
            if grasp:
                raise NotImplementedError("saturating synergy written for the point-mass glass only")
            prm = {"g": SATURATING_G, "e_s": SATURATING_E_S, **(synergy_params or {})}
            if set(prm) != {"g", "e_s"} or prm["g"] < 0 or prm["e_s"] <= 0:
                raise ValueError(f"synergy_params must be {{'g' >= 0, 'e_s' > 0}}, got {synergy_params}")
            self.sat_g, self.sat_es = float(prm["g"]), float(prm["e_s"])
            # unit drive on the targets of each group with gain > 0, as PostureSynergy.matrix adds
            # its row once per group (a muscle in two groups would get it twice)
            pos = {int(i): k for k, i in enumerate(self.act)}
            self.kind = np.zeros(len(self.act))
            for t, k in self.synergy.gains.items():
                if k:
                    for i in self.synergy.targets[t]:
                        self.kind[pos[int(i)]] += 1.0
            self.sat_K = self.sat_g                        # drive used by statics (set by the fixed point)
            self._effort_row = np.zeros(len(self.act))
        elif synergy_params:
            raise ValueError("synergy_params is only used with synergy_mode='saturating'")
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
        self._pas_act = []                                 # {sign: (c, tau_max)} (passive_cost="active")
        for j in self.passive_joints:
            pair, act = {}, {}
            for k, (name, (joint, sign)) in enumerate(torque_act.items()):
                if joint == j:
                    pair[sign] = abs(m.actuator_gear[self.trunk[k], 0]) ** 2 / self.c[nm + k]
                    act[sign] = (self.c[nm + k], abs(m.actuator_gear[self.trunk[k], 0]))
            self._pas_charge.append(pair)
            self._pas_act.append(act)
        if passive_cost == "active" and self.wrist_passive:
            raise NotImplementedError("passive_cost='active' needs a torque actuator per passive joint (no wrist)")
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
        """Equilibrium as A a = c in the independent coordinates."""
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
        if self.synergy is not None and self.synergy_mode == "linear":   # posture-dependent weights
            self.Mc = self.Mc0 @ (np.eye(len(self.act)) + self.synergy.matrix(d)[np.ix_(self.act, self.act)])
        elif self.synergy is not None:                 # saturating: effort row at this posture
            self._effort_row = self.synergy.weights(d)[self.act] / self.synergy.W
        R = np.zeros((m.nu, m.nv))
        mujoco.mju_sparse2dense(R, d.actuator_moment, d.moment_rownnz, d.moment_rowadr, d.moment_colind)
        for i, dof, f in self.moment_arm_scale:        # sensitivity: scaled moment arm (active + passive)
            tau0[dof] -= (1.0 - f) * R[i, dof] * F0[i]
            R[i, dof] *= f
        d.act[:] = 1.0
        d.ctrl[self.trunk] = 1.0
        mujoco.mj_forward(m, d)
        dF = d.actuator_force - F0                     # force per unit activation
        B = (R[self.act].T * dF[self.act]) @ self.Mc   # (nv, n_act), per unit of command
        Gx = self.G(x)
        load = grav - tau0
        if self.assist is not None:                    # exoskeleton: external force, like tau0
            load = load - self._assist_force(x)
        if not self.contacts:
            if self.synergy_mode == "saturating":      # constant drive sat_K on the targets: its
                A = Gx.T @ B                           # torque A kvec moves to the right-hand side
                return A, Gx.T @ load - A @ (self.sat_K * self.kind)
            return Gx.T @ B, Gx.T @ load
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
        top = np.hstack([Gx.T @ B, Gx.T @ Jc])
        bottom = np.hstack([np.zeros((6, B.shape[1])), np.vstack([Wf, Wm])])
        weight = self.glass_load * m.opt.gravity
        return np.vstack([top, bottom]), np.r_[Gx.T @ load, -weight, np.zeros(3)]

    # ------------------------------------------------------------- assistance
    def assist_dof(self, name):
        """Dof address of the joint `name` for an assistance torque. Allowed: the independent
        coordinates (self.names, held ones included: their equilibrium is kept) and the dependent
        joints of MyoArm's shoulder rhythm whose driver is independent. A dependent joint's torque
        t reaches the equilibrium as G^T: t * dq_dep/dq_ind on its driving coordinate (virtual
        work), it is not an extra degree of freedom. Pinned/locked joints (wrist unless freed,
        fingers) raise ValueError: their equilibrium is carried by the lock, so a torque there
        would have no effect."""
        if name in self._assist_dofs:
            return self._assist_dofs[name]
        m = self.m
        j = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, name)
        if j < 0:
            raise KeyError(f"assistance on unknown joint {name!r}")
        if int(m.jnt_type[j]) not in (int(mujoco.mjtJoint.mjJNT_HINGE), int(mujoco.mjtJoint.mjJNT_SLIDE)):
            raise ValueError(f"assistance on {name!r}: only hinge/slide joints (one dof)")
        driven = j in self.ind or any(j1 == j and j2 in self.ind for j1, j2, _ in self.coupled)
        if not driven:
            raise ValueError(f"assistance on {name!r}: joint is pinned/locked in this Posture "
                             "(its equilibrium is carried by the lock; the torque would do nothing)")
        self._assist_dofs[name] = int(m.jnt_dofadr[j])
        return self._assist_dofs[name]

    def _assist_force(self, x):
        """(nv,) assistance generalised force at posture x; self.d must hold posture x (called
        inside statics after mj_forward with zero activation)."""
        tau = np.zeros(self.m.nv)
        for name, t in self.assist(self, x).items():
            tau[self.assist_dof(name)] += float(t)
        return tau

    def assist_force(self, x):
        """Assistance at posture x: the (nv,) generalised force (Nm per dof, MuJoCo's qfrc
        convention: positive = acting to increase the joint angle, as qfrc_actuator / qfrc_applied)
        and its projection G(x)^T tau on the independent coordinates. Zeros without assist.

        In the equilibrium it adds to the actuators' force: G^T (B a + tau0 + tau_assist - g) = 0,
        so an assistance acting in the direction of the needed moment lowers what the muscles
        supply. The callable is evaluated inside statics after mj_forward at x (zero activation):
        it may read self.d (e.g. qfrc_bias) and call self.G, but must not call statics."""
        if self.assist is None:
            return np.zeros(self.m.nv), np.zeros(len(self.ind))
        self.set(x)
        self.d.act[:] = 0.0
        self.d.ctrl[:] = 0.0
        mujoco.mj_forward(self.m, self.d)
        tau = self._assist_force(x)
        return tau, self.G(x).T @ tau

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
        if self.reserve != "core":
            return self._a_of_s_variant(s)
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

    def _df(self, a):
        """f'(a) of the activation cost (reserve variants; the core f' is inlined in _a_of_s)."""
        w, e = self.w, self.reserve_eps
        if self.reserve == "zero_slope":                # r = a^2/(1-a): r' = 1/(1-a)^2 - 1
            return 2 * a + w * (1.0 / (1 - a) ** 2 - 1.0)
        if self.reserve == "smooth":                    # r = (sqrt(a^2+e^2) - e)/(1-a)
            q = np.sqrt(a ** 2 + e ** 2)
            return 2 * a + w * (a / (q * (1 - a)) + (q - e) / (1 - a) ** 2)
        return 2 * a + w / (1 - a) ** 2

    def _a_of_s_variant(self, s):
        """_a_of_s for the reserve variants (f'(0) = 0: every actuator with s > 0 is on)."""
        s = s / self.c
        a = np.zeros_like(s)
        on = s > 0.0
        if np.any(on):
            lo, hi = np.zeros(on.sum()), np.full(on.sum(), A_MAX)
            ss = s[on]
            for _ in range(60):
                mid = 0.5 * (lo + hi)
                up = self._df(mid) > ss
                hi = np.where(up, mid, hi)
                lo = np.where(up, lo, mid)
            a[on] = 0.5 * (lo + hi)
        return a

    def _f(self, a):
        """Activation cost per unit weight, f(a) = a^2 + w r(a) (reserve variant of the model)."""
        w = self.w
        if self.reserve == "zero_slope":
            return a ** 2 + w * a ** 2 / (1.0 - a)
        if self.reserve == "smooth":
            e = self.reserve_eps
            return a ** 2 + w * (np.sqrt(a ** 2 + e ** 2) - e) / (1.0 - a)
        return a ** 2 + w * a / (1.0 - a)

    def drive(self, u, x=None):
        """Activations the muscles receive for command u (u + C u; = u without coupling), at
        posture x (needed with a posture-dependent synergy; default: the last statics)."""
        if x is not None and self.synergy is not None:
            self.statics(x)
        if self.synergy_mode == "saturating":          # the drive of the last fixed point
            return self.Mc @ (u + self.sat_K * self.kind)
        return self.Mc @ u

    def synergy_effort(self, u, x):
        """Abduction effort e = w(x) . u / W (PostureSynergy, the synergy's trigger) of the voluntary
        command u at posture x; nan without a synergy. Both modes."""
        if self.synergy is None:
            return float("nan")
        self.set(x)
        self.d.act[:] = 0.0
        self.d.ctrl[:] = 0.0
        mujoco.mj_forward(self.m, self.d)
        return float(self.synergy.weights(self.d)[self.act] @ u / self.synergy.W)

    def cost_of(self, a):
        if self.reserve != "core":
            return float(np.sum(self.c * self._f(a)))
        return float(np.sum(self.c * (a ** 2 + self.w * a / (1.0 - a))))

    def activations(self, x, statics=None):
        """Optimal activations at posture x. Returns (a, cost, residual Nm, multipliers).

        Maximises the concave dual over the multipliers (one per equilibrium
        equation) with L-BFGS; a(lambda) is the closed minimiser of the separable
        Lagrangian. (A plain Newton on the dual stalled when the active actuator of
        an antagonist pair, e.g. trunk flexor/extensor, had to switch.) Checked
        against a primal SLSQP solve: same optimum to 1e-6.
        """
        A0, c0 = self.statics(x) if statics is None else statics
        if self.synergy_mode == "saturating":
            return self._saturating_fixed_point(A0, c0)
        return self._inner(A0, c0)

    SAT_TOL = 1e-6              # |K_new - K| at the saturating synergy's fixed point
    SAT_PLAIN = 8               # plain iterations before the bracketing fallback
    SAT_MAXIT = 60              # cap on inner solves per fixed point

    def _saturating_fixed_point(self, A0, c0):
        """Saturating synergy at one posture. The drive K = g min(e/e_s, 1) depends on the
        voluntary command through the effort e = row(x) . u, which makes the inner problem
        non-convex. It is solved as a fixed point on K: for a given K the drive is constant (an
        affine torque A kvec in the equilibrium, as analysis.synergy_saturation_bound.ConstantDrive)
        and the inner problem is the usual convex one; then K <- h(K) = g min(e(u*(K))/e_s, 1).
        Always started at K = g (so J*(x) is a function of x alone): plain iteration (one extra
        solve when e >= e_s at K = g, the saturated case), then, if not converged after SAT_PLAIN
        solves, Brent's method on phi(K) = h(K) - K over [0, g] (phi(0) >= 0 >= phi(g): a root
        exists; it need not be unique). Cap SAT_MAXIT inner solves. (A0, c0): statics at x computed
        with the current self.sat_K. Sets self.sat_K and self.sat = dict(K, effort, saturated,
        converged, iterations); non-convergence is reported there (and makes solve()'s ok False).

        Outer gradient: cost_and_grad differentiates the statics with the fixed point's K held
        constant. Where e > e_s, dK/dx = 0 and the envelope gradient is exact; below e_s
        (saturated False) it omits dK/dx and is approximate."""
        kv = self.kind
        c_base = c0 + A0 @ (self.sat_K * kv)
        g, es = self.sat_g, self.sat_es
        n = [0]

        def h(K):
            n[0] += 1
            sol = self._inner(A0, c_base - A0 @ (K * kv))
            e = float(self._effort_row @ sol[0])
            return g * min(e / es, 1.0), e, sol
        K = g
        Kn, e, sol = h(K)
        while abs(Kn - K) >= self.SAT_TOL and n[0] < self.SAT_PLAIN:
            K = Kn
            Kn, e, sol = h(K)
        if abs(Kn - K) >= self.SAT_TOL:
            from scipy.optimize import brentq
            try:
                K = brentq(lambda k: h(k)[0] - k, 0.0, g, xtol=self.SAT_TOL / 10,
                           maxiter=max(self.SAT_MAXIT - n[0] - 1, 1))
            except (RuntimeError, ValueError):
                K = Kn                                 # not converged: reported, not hidden
            Kn, e, sol = h(K)
        self.sat_K = float(K)
        self._sat_c = c_base - A0 @ (self.sat_K * kv)  # right-hand side at the fixed point's K
        self.sat = dict(K=self.sat_K, effort=e, saturated=bool(e >= es),
                        converged=bool(abs(Kn - K) < self.SAT_TOL), iterations=n[0])
        return sol

    def _inner(self, A0, c0, lam0=None):
        """The convex activation problem at fixed statics A0 a = c0 (see activations).

        lam0: multipliers of the unscaled equations to start the dual search from (a warm start,
        e.g. the previous control step's in the dynamic environment, envs.patient_controller);
        None (default) = zeros, bit-identical to the code without this option. Point-mass glass
        only (the grip path keeps its own warm start)."""
        if self.effort_on == "drive":
            return self._inner_drive(A0, c0)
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
            start = np.zeros(len(c)) if lam0 is None else np.asarray(lam0, float) / scale
            r = minimize(neg_dual, start, jac=True, method="L-BFGS-B",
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
        self._mu = None
        if self.drive_cap:
            nm = len(self.muscles)
            drv = self.Mc[:nm] @ a
            self.cap_info = dict(active=0, max_drive_uncapped=float(drv.max()))
            if drv.max() > 1.0:                        # uncapped optimum infeasible for the cap
                return self._inner_capped(A, c, A0, c0, scale, rho, r.x)
        return a, self.cost_of(a) + EPS_CONTACT * float(self.beta @ self.beta) + float(rho @ sl ** 2), res, lam

    def _inner_drive(self, A0, c0):
        """Inner problem with the effort charged on the received activation a = Mc u (review R3 Tier 2,
        decision.md 18): min sum c f(a) + slack s.t. (A0 Mc^-1) a + s = c0, Mc^-1 a >= 0 (the command u
        stays non-negative). Dual in (lambda, nu >= 0): a = a_of_s(A^T lambda + Mc^-T nu). a < 1 holds
        by f's barrier, so the drive cap never binds. Returns the command u = Mc^-1 a (as _inner)."""
        Mi = np.linalg.inv(self.Mc)
        Ad0 = A0 @ Mi
        scale = 1.0 / np.maximum(np.linalg.norm(Ad0, axis=1), 1e-12)
        A, c = Ad0 * scale[:, None], c0 * scale
        rho = RHO / scale ** 2
        ne, na = len(c), len(self.act)

        def primal(y):
            return self._a_of_s(A.T @ y[:ne] + Mi.T @ y[ne:])

        def neg_dual(y):
            lam, nu = y[:ne], y[ne:]
            a = primal(y)
            sl = lam / (2 * rho)
            D = self.cost_of(a) + rho @ sl ** 2 - lam @ (A @ a + sl - c) - nu @ (Mi @ a)
            return -D, np.r_[A @ a + sl - c, Mi @ a]
        r = minimize(neg_dual, np.zeros(ne + na), jac=True, method="L-BFGS-B",
                     bounds=[(None, None)] * ne + [(0.0, None)] * na,
                     options={"maxiter": 20000, "maxcor": 30, "gtol": 1e-10, "ftol": 1e-15})
        a = primal(r.x)
        lam, nu = r.x[:ne], r.x[ne:]
        u = np.maximum(Mi @ a, 0.0)
        sl = lam / (2 * rho)
        self.beta, self._mu, self._nu, self._Mi = np.zeros(0), None, nu.copy(), Mi
        nm = len(self.muscles)
        self.cap_info = dict(active=0, max_drive_uncapped=float(a[:nm].max()), max_drive=float(a[:nm].max()),
                             cap_violation=0.0, cap_ok=True)
        return u, self.cost_of(a) + float(rho @ sl ** 2), float(np.linalg.norm(c0 - A0 @ u)), lam * scale

    CAP_TOL = 1e-6              # received drive may exceed 1 by at most this at the capped optimum

    def _inner_capped(self, A, c, A0, c0, scale, rho, lam_start):
        """Inner problem with the received-drive constraints Mr u <= 1 (Mr: muscle rows of Mc with
        off-diagonal coupling). Dual in (lambda, mu), mu >= 0 (L-BFGS-B bounds): the Lagrangian's
        minimiser is u = a_of_s(A^T lambda - Mr^T mu); d(-D)/dmu = 1 - Mr u. Point-mass glass only."""
        na, nm = len(self.act), len(self.muscles)
        off = self.Mc[:nm] - np.eye(nm, len(self.act))
        rows = np.where(np.any(np.abs(off) > 0, axis=1))[0]
        Mr = self.Mc[rows]
        ne = len(c)

        def primal(y):
            return self._a_of_s(A.T @ y[:ne] - Mr.T @ y[ne:])

        def neg_dual(y):
            lam, mu = y[:ne], y[ne:]
            u = primal(y)
            sl = lam / (2 * rho)
            D = self.cost_of(u) + rho @ sl ** 2 - lam @ (A @ u + sl - c) + mu @ (Mr @ u - 1.0)
            return -D, -np.r_[c - A @ u - sl, Mr @ u - 1.0]
        y0 = np.r_[lam_start, np.zeros(len(rows))]
        r = minimize(neg_dual, y0, jac=True, method="L-BFGS-B",
                     bounds=[(None, None)] * ne + [(0.0, None)] * len(rows),
                     options={"maxiter": 20000, "maxcor": 30, "gtol": 1e-10, "ftol": 1e-15})
        u = primal(r.x)
        self.beta = np.zeros(0)
        lam, mu = r.x[:ne], r.x[ne:]
        sl = lam / (2 * rho)
        res = float(np.linalg.norm(c0 - A0 @ u))
        drv = Mr @ u
        self._mu, self._cap_rows = mu.copy(), rows
        self.cap_info = dict(self.cap_info, active=int(np.sum(mu > 0)), max_drive=float(drv.max()),
                             cap_violation=float(max(drv.max() - 1.0, 0.0)),
                             cap_ok=bool(drv.max() <= 1.0 + self.CAP_TOL))
        return u, self.cost_of(u) + float(rho @ sl ** 2), res, lam * scale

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
        if self.passive_cost == "active":              # sensitivity: c f(|tau|/tau_max), as the actuator
            for t, act in zip(tau, self._pas_act):
                if t != 0.0:
                    c, tmax = act[1 if t > 0 else -1]
                    u = abs(t) / tmax
                    J += c * self._f(min(u, A_MAX)) if u < A_MAX else np.inf
            return float(J)
        for t, pair in zip(tau, self._pas_charge):
            if t != 0.0:
                J += t ** 2 / pair[1 if t > 0 else -1]
        return float(J)

    def cost_and_grad(self, x, h=1e-6):
        """Optimal inner cost J*(x) and its gradient (envelope theorem:
        dJ*/dx = -lambda^T (dA/dx a* - dc/dx); only the statics are differentiated)."""
        A, c = self.statics(x)
        a, cost, res, lam = self.activations(x, (A, c))
        if self.synergy_mode == "saturating":          # statics at the fixed point's K (held constant)
            c = self._sat_c
        z = np.r_[a, self.beta]
        mu = self._mu                                  # received-drive cap multipliers (or None)
        if mu is not None:
            rows = self._cap_rows
            Mr = self.Mc[rows].copy()
        g = np.zeros(len(x))
        drive = self.effort_on == "drive"
        if drive:                                      # primal = received activation (see _inner_drive)
            Mi, nu = self._Mi, self._nu
            Ad, ar = A @ Mi, self.Mc @ a
        for k in range(len(x)):
            if self.lo[k] == self.hi[k]:               # held coordinate: never moves
                continue
            xp = x.copy()
            xp[k] += h
            Ap, cp = self.statics(xp)
            if drive:                                  # Lagrangian at fixed (a, lambda, nu)
                Mip = np.linalg.inv(self.Mc)
                g[k] = (-lam @ ((Ap @ Mip - Ad) @ ar - (cp - c)) - nu @ ((Mip - Mi) @ ar)) / h
                continue
            g[k] = -lam @ ((Ap - A) @ z - (cp - c)) / h
            if mu is not None:                         # + mu^T dMr/dx u (Lagrangian of the cap)
                g[k] += mu @ ((self.Mc[rows] - Mr) @ a) / h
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
        contact_normal = (self.beta.reshape(-1, FRICTION_DIRECTIONS).sum(axis=1) if self.contacts else np.zeros(0))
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
        extra = {}
        if self.synergy_mode == "saturating":          # an unconverged fixed point is not a solution
            ok = ok and self.sat["converged"]
            extra = {"synergy_" + k: v for k, v in self.sat.items()}
        if self.drive_cap:                             # capped optimum must meet the cap
            ok = ok and self.cap_info.get("cap_ok", True)
            extra.update({"cap_" + k: v for k, v in self.cap_info.items()})
        return dict(x=x, a=a, cost=cost, **extra, equilibrium_residual=res, wrist_error_mm=err_mm, wrist=wrist, grip_tilt_deg=tilt,
                    grip_side_tilt_deg=side, contact_normal=contact_normal,
                    ok=bool(ok), message=r.message, nit=r.nit, names=self.names)
