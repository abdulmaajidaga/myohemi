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
  posture (gravity has no moment about the vertical axis).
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

from myohemi.models.seated import TRUNK_ACTUATORS, TRUNK_JOINTS, trunk_passive_torques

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
A_MAX = 1.0 - 1e-6
RHO = 1e5            # cost per (Nm)^2 of unbalanced generalised force (reserve slack): 1 Nm costs 1e5


class Posture:
    """Kinematics, statics and the nested optimisation on a seated model."""

    def __init__(self, m, w=1.0, free_wrist=False, weights=None, trunk_passive=True):
        self.m, self.d, self.w = m, mujoco.MjData(m), float(w)
        jid = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, n)
        self.names = INDEPENDENT + (WRIST_JOINTS if free_wrist else ())
        self.ind = [jid(n) for n in self.names]
        if min(self.ind) < 0:
            raise KeyError("model lacks an independent coordinate (use models.seated)")
        self.qadr = np.array([m.jnt_qposadr[j] for j in self.ind])
        self.dadr = np.array([m.jnt_dofadr[j] for j in self.ind])
        self.lo = np.array([m.jnt_range[j][0] for j in self.ind])
        self.hi = np.array([m.jnt_range[j][1] for j in self.ind])
        self.pinned = [jid(n) for n in PINNED if jid(n) >= 0 and n not in self.names]
        self.coupled = [(m.eq_obj1id[i], m.eq_obj2id[i], m.eq_data[i][:5].copy()) for i in range(m.neq)
                        if m.eq_type[i] == mujoco.mjtEq.mjEQ_JOINT and m.eq_active0[i]]
        self.muscles = np.where(m.actuator_dyntype == mujoco.mjtDyn.mjDYN_MUSCLE)[0]
        self.trunk = np.array([mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_ACTUATOR, n) for n in TRUNK_ACTUATORS])
        self.act = np.r_[self.muscles, self.trunk]           # optimisation order: muscles, then trunk
        # per-actuator effort weights c (cost sum c_i [a_i^2 + w a_i/(1-a_i)]); ones = unweighted
        self.c = np.ones(len(self.act)) if weights is None else np.asarray(weights, float)
        if self.c.shape != (len(self.act),) or np.any(self.c <= 0):
            raise ValueError(f"weights must be {len(self.act)} positive values (muscles, then trunk)")
        self.sites = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SITE, s) for s in WRIST_SITES]
        self.trunk_passive = trunk_passive         # McGill 1994 passive trunk stiffness (models.seated)
        self.trunk_dofs = np.array([m.jnt_dofadr[jid(n)] for n in TRUNK_JOINTS])
        # passive trunk load is charged like the actuator acting in the same direction
        # (decision.md 11c): per trunk joint, (weight, strength) for + and - torque
        nm = len(self.muscles)
        self._pas_charge = []
        for j in TRUNK_JOINTS:
            pair = {}
            for k, (name, (joint, sign)) in enumerate(TRUNK_ACTUATORS.items()):
                if joint == j:
                    pair[sign] = (self.c[nm + k], abs(m.actuator_gear[self.trunk[k], 0]))
            self._pas_charge.append(pair)
        self.trunk_ind = [self.names.index(n) for n in TRUNK_JOINTS]
        self.trunk_qadr = np.array([m.jnt_qposadr[jid(n)] for n in TRUNK_JOINTS])
        self.grip = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, b) for b in GRIP_BODIES]

    # ------------------------------------------------------------ kinematics
    def set(self, x):
        m, d = self.m, self.d
        d.qpos[:] = m.qpos0
        d.qpos[self.qadr] = x
        for j in self.pinned:
            d.qpos[m.jnt_qposadr[j]] = 0.0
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

    # ---------------------------------------------------------------- statics
    def statics(self, x):
        """Equilibrium as A a = c in the independent coordinates."""
        m, d = self.m, self.d
        self.set(x)
        d.act[:] = 0.0
        d.ctrl[:] = 0.0
        mujoco.mj_forward(m, d)
        tau0 = d.qfrc_actuator.copy()                   # muscles' passive force
        if self.trunk_passive:                         # trunk tissues' passive moment
            tau0[self.trunk_dofs] += trunk_passive_torques(*d.qpos[self.trunk_qadr])
        grav = d.qfrc_bias.copy()                       # zero velocity: gravity only
        F0 = d.actuator_force.copy()
        R = np.zeros((m.nu, m.nv))
        mujoco.mju_sparse2dense(R, d.actuator_moment, d.moment_rownnz, d.moment_rowadr, d.moment_colind)
        d.act[:] = 1.0
        d.ctrl[self.trunk] = 1.0
        mujoco.mj_forward(m, d)
        dF = d.actuator_force - F0                     # force per unit activation
        B = R[self.act].T * dF[self.act]               # (nv, n_act)
        Gx = self.G(x)
        return Gx.T @ B, Gx.T @ (grav - tau0)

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

    def cost_of(self, a):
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
        # Row scaling: equations range from ~0.3 Nm (wrist) to ~300 Nm (trunk); dividing
        # each by its row norm gives the same solution set and a well-conditioned dual.
        scale = 1.0 / np.maximum(np.linalg.norm(A0, axis=1), 1e-12)
        A, c = A0 * scale[:, None], c0 * scale
        # Reserve slack (OpenSim's remedy for infeasible static optimisation): A a + s = c with
        # cost RHO * s_unscaled^2, so every posture has a finite, smooth cost and the outer
        # search is not stranded on an infeasible plateau. In scaled units the slack cost is
        # rho_k s_k^2 with rho_k = RHO / scale_k^2, minimised at s_k = lam_k / (2 rho_k).
        rho = RHO / scale ** 2

        def neg_dual(lam):
            a = self._a_of_s(A.T @ lam)
            sl = lam / (2 * rho)
            D = self.cost_of(a) + rho @ sl ** 2 - lam @ (A @ a + sl - c)
            return -D, -(c - A @ a - sl)
        r = minimize(neg_dual, np.zeros(len(c)), jac=True, method="L-BFGS-B",
                     options={"maxiter": 5000, "gtol": 1e-10, "ftol": 1e-15})
        a = self._a_of_s(A.T @ r.x)
        sl = r.x / (2 * rho)
        res = float(np.linalg.norm(c0 - A0 @ a))
        lam = r.x * scale                              # multipliers of the unscaled equations
        return a, self.cost_of(a) + float(rho @ sl ** 2), res, lam

    def passive_load_cost(self, x):
        """Cost of the passive trunk moments, charged like the trunk actuator acting in the
        same direction: sum c_d (|tau_passive| / tau_max,d)^2. Without it the cheapest
        posture can 'hang' the trunk on its passive tissues (a 30 deg sideways lean with
        the whole gravity load on passive stiffness and none on muscle)."""
        if not self.trunk_passive:
            return 0.0
        tau = trunk_passive_torques(*[x[i] for i in self.trunk_ind])
        J = 0.0
        for t, pair in zip(tau, self._pas_charge):
            if t != 0.0:
                c, tmax = pair[1 if t > 0 else -1]
                J += c * (t / tmax) ** 2
        return float(J)

    def cost_and_grad(self, x, h=1e-6):
        """Optimal inner cost J*(x) and its gradient (envelope theorem:
        dJ*/dx = -lambda^T (dA/dx a* - dc/dx); only the statics are differentiated)."""
        A, c = self.statics(x)
        a, cost, res, lam = self.activations(x, (A, c))
        g = np.zeros(len(x))
        for k in range(len(x)):
            xp = x.copy()
            xp[k] += h
            Ap, cp = self.statics(xp)
            g[k] = -lam @ ((Ap - A) @ a - (cp - c)) / h
        Jp = self.passive_load_cost(x)
        for i in self.trunk_ind:
            xp = x.copy()
            xp[i] += h
            g[i] += (self.passive_load_cost(xp) - Jp) / h
        return cost + Jp, g, res

    # ---------------------------------------------------------- outer (posture)
    def solve(self, target, x0, upright=False, sagittal=False, tol_mm=0.5, tol_deg=1.0, maxiter=300,
              infeasible_cost=1e4):
        """Optimal posture holding the wrist at `target` (world, m), starting from x0.

        upright: also keep the grip line (index to little-finger MCP) vertical,
        index on top: the glass upright in a thumb-up grip (a task constraint).
        sagittal: only forbid sideways tilt of the grip line (its X component 0,
        index on top): the glass may tilt toward the face, by an amount the cost
        decides (drinking).
        """
        target = np.asarray(target, float)

        def J(x):
            cost, g, res = self.cost_and_grad(x)          # includes the reserve-slack cost
            return cost, g
        cons = [{"type": "eq", "fun": lambda x: self.wrist(x) - target, "jac": lambda x: self.wrist_jac(x)}]
        if upright or sagittal:
            k = slice(0, 2) if upright else slice(0, 1)
            cons += [{"type": "eq", "fun": lambda x: self.grip_axis(x)[k], "jac": lambda x: self.grip_axis_jac(x)[k]},
                     {"type": "ineq", "fun": lambda x: self.grip_axis(x)[2:], "jac": lambda x: self.grip_axis_jac(x)[2:]}]
        r = minimize(J, np.clip(x0, self.lo, self.hi), jac=True, method="SLSQP", constraints=cons,
                     bounds=list(zip(self.lo, self.hi)), options={"maxiter": maxiter, "ftol": 1e-10})
        x = r.x
        a, cost, res, lam = self.activations(x)
        cost += self.passive_load_cost(x)
        err_mm = 1000 * np.linalg.norm(self.wrist(x) - target)
        tilt = float(np.degrees(np.arccos(np.clip(self.grip_axis(x)[2], -1, 1))))
        side = float(np.degrees(np.arcsin(np.clip(abs(self.grip_axis(x)[0]), 0, 1))))
        ok = err_mm < tol_mm and res < 1e-3 and (not upright or tilt < tol_deg) and (not sagittal or side < tol_deg)
        return dict(x=x, a=a, cost=cost, equilibrium_residual=res, wrist_error_mm=err_mm, grip_tilt_deg=tilt,
                    grip_side_tilt_deg=side,
                    ok=bool(ok), message=r.message, nit=r.nit, names=self.names)
