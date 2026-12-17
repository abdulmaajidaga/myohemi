"""
Reference patient controller of design B (notes/design_B.md): computed muscle control (CMC;
Thelen, Anderson & Delp 2003, J Biomech 36:321; Thelen & Anderson 2006) on A's inner problem.

At each control step, for the independent coordinates x of the Posture (trunk, shoulder, elbow,
forearm, neck, wrist):

1. desired acceleration  xdd* = xdd_plan + Kp (x_plan - x) + Kd (xd_plan - xd), critically damped:
   wn = 4 / (zeta Ts) with zeta = 1 and the 2% settling time Ts = 0.1 s, so wn = 40 rad/s,
   Kp = wn^2 = 1600 s^-2, Kd = 2 zeta wn = 80 s^-1 (Thelen 2003 used Kv = 2 sqrt(Kp)); the same for
   every coordinate, healthy and stroke, not fitted.
2. required generalised force, projected on the independent coordinates exactly as
   Posture.statics projects the static load (G(x)^T, MyoArm's shoulder-rhythm couplings; the fingers
   are welded in the simulation model, envs.plan.dynamic_model):

       G^T B(x, xd) u = G^T [ M qdd + b(q, qd) - f_joint(qd) - tau0(q) - tau_tissue(q) - tau_exo ]

   with qdd = G xdd* + (d/dt G) xd (the rhythm's second-order term, p''(x) xd^2), M the joint-space
   inertia (armature included), b = qfrc_bias (gravity + Coriolis/centrifugal), f_joint = MyoArm's
   joint damping (qfrc_passive; zero at rest), tau0 the muscles' passive force, tau_tissue the
   trunk/neck passive tissue (McGill 1994, Liu 2025; applied to the simulation as qfrc_applied),
   tau_exo the exoskeleton torque (the patient feels the device as an external force, as in A).
   B is the actuators' generalised force per unit of voluntary command at the current state, so the
   muscles' force-velocity factor at the current fibre velocity is included, and the coupling chain
   (posture-dependent synergy, co-contraction) is in it as in A.
   The equality constraints' forces drop out under G^T (their Jacobian annihilates G), which is why
   the projection is exact. At xd = xdd = 0 the equation is Posture.statics' (A, c) (tests).
3. the voluntary command u = A's Posture._inner on this equation (effort + reserve slack, effort
   weights, drive cap), unchanged; its dual search is warm-started from the previous step's
   multipliers (speed only).
4. the received drive Mc u is the muscles' excitation (ctrl); MuJoCo's activation dynamics
   (tau_act 10 ms, tau_deact 40 ms) filter it. The trunk and neck torque actuators have no
   dynamics (ctrl = u).
"""
from __future__ import annotations

import mujoco
import numpy as np

SETTLING_TIME = 0.1          # s, 2% settling time of the tracking error (critically damped)
ZETA = 1.0
WN = 4.0 / (ZETA * SETTLING_TIME)
KP = WN ** 2                 # 1600 s^-2
KD = 2.0 * ZETA * WN         # 80 s^-1


class PatientController:
    """CMC on a controller.posture.Posture P whose model is the simulation model."""

    def __init__(self, P, kp=KP, kd=KD, warm_start=True):
        """warm_start: start each step's dual search from the previous step's multipliers
        (Posture._inner(lam0=...)); a numerical device, the optimum is the same to the solver
        tolerance. reset() forgets them."""
        self.P = P
        self.warm_start = bool(warm_start)
        self._lam = None
        self.m = P.m
        self.d = mujoco.MjData(P.m)                    # scratch state (never the simulation's)
        self.kp, self.kd = float(kp), float(kd)
        self.ind = np.array(P.ind)
        # coupled (dependent) joints: (dof of j1, column of the driver, polynomial coefficients)
        col = {j: k for k, j in enumerate(P.ind)}
        self._coupled = [(int(self.m.jnt_dofadr[j1]), col[j2], c) for j1, j2, c in P.coupled if j2 in col]
        nm = len(P.muscles)
        self.nm = nm

    def reset(self):
        self._lam = None

    # ------------------------------------------------------------ state
    def x_of(self, d):
        """Independent coordinates (rad) and their velocities of the simulation state d."""
        return d.qpos[self.P.qadr].copy(), d.qvel[self.P.dadr].copy()

    def tissue_torque(self, qpos):
        """(nv,) passive tissue generalised force (trunk, neck) at qpos, as Posture.statics adds it."""
        P = self.P
        tau = np.zeros(self.m.nv)
        if P.trunk_passive:
            tau[P.passive_dofs] = P.passive_torques(qpos[P.passive_qadr])
        return tau

    def qdd_full(self, x, xd, xdd):
        """All-DOF acceleration of the independent accelerations xdd, rhythm couplings exact."""
        G = self.P.G(x)
        qdd = G @ xdd
        for dof, k, c in self._coupled:
            qdd[dof] += sum(i * (i - 1) * c[i] * x[k] ** (i - 2) for i in range(2, 5)) * xd[k] ** 2
        return qdd

    # ------------------------------------------------------------ equation
    def equation(self, qpos, qvel, xdd, tau_ext=None):
        """(A, c) of the dynamic equilibrium A u = c at the state (qpos, qvel) for independent
        accelerations xdd and an external generalised force tau_ext (nv,; the exoskeleton).
        Also sets P.Mc to the coupling at this state (as Posture.statics does)."""
        P, m, d = self.P, self.m, self.d
        d.qpos[:] = qpos
        d.qvel[:] = qvel
        d.act[:] = 0.0
        d.ctrl[:] = 0.0
        d.qfrc_applied[:] = 0.0
        mujoco.mj_forward(m, d)
        x, xd = qpos[P.qadr], qvel[P.dadr]
        tau0 = d.qfrc_actuator.copy() + self.tissue_torque(qpos)
        bias = d.qfrc_bias.copy()
        fjoint = d.qfrc_passive.copy()
        F0 = d.actuator_force.copy()
        if P.synergy is not None:
            P.Mc = P.Mc0 @ (np.eye(len(P.act)) + P.synergy.matrix(d)[np.ix_(P.act, P.act)])
        R = np.zeros((m.nu, m.nv))
        mujoco.mju_sparse2dense(R, d.actuator_moment, d.moment_rownnz, d.moment_rowadr, d.moment_colind)
        Mq = np.zeros(m.nv)
        mujoco.mj_mulM(m, d, Mq, self.qdd_full(x, xd, np.asarray(xdd, float)))
        d.act[:] = 1.0
        d.ctrl[P.trunk] = 1.0
        mujoco.mj_forward(m, d)
        dF = d.actuator_force - F0
        B = (R[P.act].T * dF[P.act]) @ P.Mc
        G = P.G(x)
        load = Mq + bias - fjoint - tau0
        if tau_ext is not None:
            load = load - tau_ext
        return G.T @ B, G.T @ load

    # ------------------------------------------------------------ command
    def command(self, qpos, qvel, plan_q, plan_qd, plan_qdd, tau_ext=None):
        """Voluntary command u (muscles, then torque actuators: P.act order) and a dict of what the
        step solved: xdd*, slack (unproduced generalised force, Nm per equation), drive (received,
        muscles), cost, residual."""
        P = self.P
        x, xd = qpos[P.qadr], qvel[P.dadr]
        xdd = plan_qdd + self.kp * (plan_q - x) + self.kd * (plan_qd - xd)
        A, c = self.equation(qpos, qvel, xdd, tau_ext)
        lam0 = self._lam if self.warm_start and self._lam is not None and len(self._lam) == len(c) else None
        u, cost, res, lam = P._inner(A, c, lam0)
        self._lam = lam
        drive = P.Mc @ u
        return u, dict(xdd=xdd, slack=c - A @ u, drive=drive[:self.nm], cost=cost, residual=res,
                       cap=dict(P.cap_info) if P.drive_cap else None)

    def ctrl_of(self, u, drive):
        """MuJoCo ctrl vector (nu,) for a command: received drive on the muscles, u on the torque
        actuators. MuJoCo clamps ctrl to the actuators' ctrlrange [0, 1]."""
        ctrl = np.zeros(self.m.nu)
        ctrl[self.P.muscles] = drive
        ctrl[self.P.trunk] = u[self.nm:]
        return ctrl
