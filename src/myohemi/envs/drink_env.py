"""
Design B (notes/design_B.md): dynamic drinking environments (Gymnasium).

* ``DrinkExoEnv`` (main): the action is the exoskeleton's joint torques; the simulated patient is the
  reference controller (envs.patient_controller: CMC on A's inner problem) following A's plan
  (envs.plan: A's Pick and sip postures, minimum-jerk path, healthy movement time, then a 1 s hold).
* ``DrinkMuscleEnv`` (secondary): the action is the voluntary command of every actuator (63 muscles,
  6 trunk, 2 neck; 0-1); the impairment stages sit between it and the muscles as in A: weakness in
  the model, coupling (posture-dependent synergy, then co-contraction) clipped to [0, 1]
  (MyoSuite's LinearCoupling semantic), optional spasticity (impairment.spasticity.SpasticReflex,
  off by default: no parameter is set in this project).

Shared: the simulation model of envs.plan.dynamic_model (A's sip model, fingers welded, contacts
off, MyoArm's 0.002 s Euler step), control period 0.01 s (5 physics steps, ctrl held), passive
trunk/neck tissue applied every physics step (qfrc_applied, as Posture.statics adds it).

Observation (both): x (independent coordinates, rad; order ``names``), xd (rad/s), the wrist (mean
of the two styloid sites, m, world) and its velocity (m/s), the movement phase s in [0, 1], the
glass tilt from vertical (rad). DrinkExoEnv adds the muscle activations only with
``observe_muscles=True`` (an exoskeleton does not see muscles); DrinkMuscleEnv always adds them.

Rewards (documented defaults; replace by wrapping): DrinkExoEnv: minus the patient's effort in the
step, -sum c_i u_i^2 dt (A's effort weights). DrinkMuscleEnv (task terms only): minus the wrist's
distance to the planned wrist (m) every step, +1 on the last step if the sip succeeded.

Episode score (``episode_summary``): success (lips within 10 mm of the lowest rim point and glass
tilt within 10 deg of the sip tilt at the end), tracking RMS over the movement, max drift in the
hold, effort and reserve-slack integrals, max received drive, synergy trigger, trunk excursion,
exoskeleton peak/RMS torque, power and work.
"""
from __future__ import annotations

import time

import gymnasium as gym
import mujoco
import numpy as np

from myohemi.controller.posture import sip_tilt
from myohemi.envs import plan as PL
from myohemi.envs import patient_controller as PC
from myohemi.envs.patient_controller import PatientController

DT_CONTROL = 0.01
HOLD_S = 1.0
SUCCESS_MM, SUCCESS_TILT_DEG = 10.0, 10.0
EXO_JOINTS = ("shoulder_elv", "elv_angle", "shoulder_rot", "elbow_flexion", "pro_sup")
EXO_LIMITS = {"shoulder_elv": 20.0, "elv_angle": 20.0, "shoulder_rot": 20.0, "elbow_flexion": 10.0, "pro_sup": 2.0}
_DURATION = {}


def healthy_duration():
    """Healthy cohort mean Pick -> Drink time (s), envs.plan.movement_duration (cached)."""
    if "T" not in _DURATION:
        _DURATION["T"] = PL.movement_duration("healthy")[0]
    return _DURATION["T"]


class _DrinkBase(gym.Env):
    metadata = {"render_modes": []}

    def __init__(self, group="healthy", trial=None, seed=None, dt=DT_CONTROL, hold=HOLD_S, T=None,
                 endpoints=None, scales=None, plan_assist=None, settling_time=None, verbose=False):
        """group: "healthy" / "stroke" (A's deficits for that group). trial: an MHH trial id (default:
        the group's first cohort trial); it sets the arm scaling and A's plan. endpoints: (x_start,
        x_end) in the order of ``names`` to bypass A's plan (tests, custom movements); scales: (s_upper,
        s_fore) with endpoints (default 1, 1). T: movement time (default: healthy_duration()). hold:
        seconds the end posture is held. settling_time: the CMC tracking settling time (default
        patient_controller.SETTLING_TIME, 0.1 s; sensitivity only). plan_assist: a bench.assist law under which A re-solves the
        two postures (the patient adapts its plan to the device statically), None = none."""
        from myohemi.controller.drinking import RIM_HEIGHT_FROZEN, cohort_trials
        self.group = group
        self.plan_info = None
        if endpoints is None:
            trial = trial or cohort_trials(group, first_only=True)[0]
            self.plan_info = PL.plan_for_trial(group, trial, assist=plan_assist, verbose=verbose)
            scales = (self.plan_info["s_upper"], self.plan_info["s_fore"])
        self.trial = trial
        self.scales = tuple(scales or (1.0, 1.0))
        self.m, self.strength = PL.dynamic_model(*self.scales, group)
        self.d = mujoco.MjData(self.m)
        self.P = PL.patient_posture(self.m, group)
        ts = PC.SETTLING_TIME if settling_time is None else float(settling_time)
        wn = 4.0 / (PC.ZETA * ts)
        self.ctl = PatientController(self.P, kp=wn ** 2, kd=2 * PC.ZETA * wn)
        self.names = self.P.names
        if endpoints is None:
            x0, x1 = PL.endpoints(self.plan_info, self.names)
        else:
            x0, x1 = (np.asarray(e, float) for e in endpoints)
        self.T = healthy_duration() if T is None else float(T)
        self.plan = PL.MinJerkPlan(x0, x1, self.T, hold)
        self.dt = float(dt)
        self.n_sub = int(round(self.dt / self.m.opt.timestep))
        if abs(self.n_sub * self.m.opt.timestep - self.dt) > 1e-12:
            raise ValueError(f"dt {dt} is not a multiple of the physics timestep {self.m.opt.timestep}")
        self.n_steps = int(np.ceil(self.plan.duration / self.dt - 1e-9))
        self.rim_height, self.sip_tilt = RIM_HEIGHT_FROZEN, sip_tilt()
        self.n = len(self.names)
        self.nm = len(self.P.muscles)
        self._seed = seed
        self._wrist_plan_cache = {}
        self.observation_space = gym.spaces.Box(-np.inf, np.inf, (self._obs_dim(),), np.float64)

    # ------------------------------------------------------------ geometry of a state
    def _kin(self, qpos):
        """Run kinematics of qpos on the Posture's scratch data (not the simulation's)."""
        self.P.d.qpos[:] = qpos
        mujoco.mj_kinematics(self.m, self.P.d)
        return self.P.d

    def wrist(self, d=None):
        d = self.d if d is None else d
        return d.site_xpos[self.P.sites].mean(axis=0).copy()

    def wrist_vel(self):
        J = np.zeros((3, self.m.nv))
        for s in self.P.sites:
            Js = np.zeros((3, self.m.nv))
            mujoco.mj_jacSite(self.m, self.d, Js, None, s)
            J += Js / len(self.P.sites)
        return J @ self.d.qvel

    def glass_state(self, d=None):
        """(tilt from vertical rad, lowest rim point - lips (3,) m) of state d (Posture.rim's
        geometry, evaluated on the simulated configuration, dependent joints as simulated)."""
        P = self.P
        d = self.d if d is None else d
        p2, p5 = d.xpos[P.grip[0]], d.xpos[P.grip[1]]
        u = (p2 - p5) / np.linalg.norm(p2 - p5)
        mid = 0.5 * (p2 + p5)
        dist = mid - d.xpos[P.hand_prox]
        dist -= (dist @ u) * u
        nrm = np.cross(u, dist / np.linalg.norm(dist))
        from myohemi.controller.posture import GLASS_RADIUS
        A = mid + nrm * (GLASS_RADIUS + P.palm_skin)
        down = np.array([0.0, 0.0, -1.0]) + u[2] * u
        C = A + u * self.rim_height + GLASS_RADIUS * down / np.linalg.norm(down)
        return float(np.arccos(np.clip(u[2], -1, 1))), C - d.site_xpos[P.mouth]

    def wrist_plan(self, t):
        q, _, _ = self.plan(t)
        self.P.set(q)
        mujoco.mj_kinematics(self.m, self.P.d)
        return self.P.d.site_xpos[self.P.sites].mean(axis=0).copy()

    # ------------------------------------------------------------ observation
    def _obs_dim(self):
        return 2 * self.n + 8

    def _obs(self):
        x, xd = self.ctl.x_of(self.d)
        tilt, _ = self.glass_state()
        return np.r_[x, xd, self.wrist(), self.wrist_vel(), self.plan.phase(self.d.time), tilt]

    # ------------------------------------------------------------ simulation
    def _set_posture(self, x):
        mujoco.mj_resetData(self.m, self.d)          # also clears solver warm starts: deterministic reset
        self.ctl.reset()
        self.P.set(x)
        self.d.qpos[:] = self.P.d.qpos
        self.d.qvel[:] = 0.0
        self.d.act[:] = 0.0
        self.d.ctrl[:] = 0.0
        self.d.qfrc_applied[:] = 0.0
        self.d.time = 0.0

    def _physics(self, ctrl, tau_ext):
        """n_sub physics steps with ctrl held; tissue torque updated every step. False if the state
        became non-finite."""
        d = self.d
        d.ctrl[:] = ctrl
        for _ in range(self.n_sub):
            d.qfrc_applied[:] = self.ctl.tissue_torque(d.qpos) + tau_ext
            mujoco.mj_step(self.m, d)
        return bool(np.all(np.isfinite(d.qpos)) and np.all(np.isfinite(d.qvel)) and np.all(np.isfinite(d.act)))

    def _record_reset(self):
        self.log = {k: [] for k in ("t", "x", "x_plan", "u", "drive", "act", "slack", "effort", "tau_exo",
                                    "power", "synergy_e", "wrist", "residual")}
        self._t_wall = time.time()

    def _log_step(self, t, x, xp, u, drive, slack, tau_vec, xd, residual):
        L = self.log
        nm = self.nm
        c = self.P.c
        L["t"].append(t)
        L["x"].append(x)
        L["x_plan"].append(xp)
        L["u"].append(u)
        L["drive"].append(drive)
        L["act"].append(self.d.act.copy())
        L["slack"].append(slack)
        L["effort"].append(float(np.sum(c * u ** 2)))
        L["tau_exo"].append(tau_vec)
        L["power"].append(float(tau_vec @ self._exo_qvel()) if len(tau_vec) else 0.0)
        L["synergy_e"].append(self._synergy_e(u))
        L["wrist"].append(self.wrist())
        L["residual"].append(residual)

    def _exo_qvel(self):
        return np.zeros(0)

    def _synergy_e(self, u):
        P = self.P
        if P.synergy is None:
            return float("nan")
        return float(P.synergy.weights(self.ctl.d)[P.act] @ u / P.synergy.W)   # ctl.d: state of the last equation

    def episode_summary(self):
        """Score of the episode so far (see module docstring). Angles in deg, lengths in mm."""
        L = {k: np.asarray(v) for k, v in self.log.items()}
        t = L["t"]
        if len(t) == 0:
            return {}
        err = np.degrees(L["x"] - L["x_plan"])
        move, hold = t < self.T, t >= self.T
        tilt, rim = self.glass_state()
        x_end = self.plan.x1
        drift = np.degrees(np.abs(L["x"][hold] - x_end)) if hold.any() else np.zeros((0, self.n))
        tau = L["tau_exo"]
        trunk = [self.names.index(n) for n in ("trunk_forward_lean", "trunk_lateral_lean", "trunk_axial_rotation")]
        out = dict(
            group=self.group, trial=self.trial, T_s=self.T, steps=len(t), unstable=bool(self._unstable),
            success=bool(np.linalg.norm(rim) * 1000 < SUCCESS_MM
                         and abs(np.degrees(tilt - self.sip_tilt)) < SUCCESS_TILT_DEG),
            lips_rim_mm=float(1000 * np.linalg.norm(rim)), tilt_error_deg=float(np.degrees(tilt - self.sip_tilt)),
            tracking_rms_deg=float(np.sqrt(np.mean(err[move] ** 2))) if move.any() else np.nan,
            tracking_max_deg=float(np.max(np.abs(err[move]))) if move.any() else np.nan,
            hold_drift_max_deg=float(drift.max()) if drift.size else np.nan,
            hold_drift_end_deg=float(drift[-1].max()) if drift.size else np.nan,
            hold_drift_coord=self.names[int(np.argmax(drift.max(axis=0)))] if drift.size else "",
            effort_integral=float(np.sum(L["effort"]) * self.dt),
            effort_integral_move=float(np.sum(L["effort"][move]) * self.dt),
            effort_integral_hold=float(np.sum(L["effort"][hold]) * self.dt),
            slack_integral=float(np.sum(L["slack"] ** 2) * self.dt),
            slack_max_Nm=float(np.max(np.abs(L["slack"]))),
            max_drive=float(L["drive"].max()),
            synergy_e_max=float(np.nanmax(L["synergy_e"])) if np.any(np.isfinite(L["synergy_e"])) else np.nan,
            trunk_excursion_deg=float(np.degrees(np.max(np.abs(L["x"][:, trunk] - L["x"][0, trunk])))),
            wall_s=time.time() - self._t_wall)
        if tau.size and tau.shape[1]:
            out.update(exo_peak_Nm=float(np.max(np.abs(tau))), exo_rms_Nm=float(np.sqrt(np.mean(tau ** 2))),
                       exo_power_peak_W=float(np.max(np.abs(L["power"]))),
                       exo_work_pos_J=float(np.sum(np.maximum(L["power"], 0)) * self.dt),
                       exo_work_neg_J=float(np.sum(np.minimum(L["power"], 0)) * self.dt))
        return out


class DrinkExoEnv(_DrinkBase):
    """Exoskeleton torques in, the simulated patient (CMC on A's inner problem) inside."""

    def __init__(self, group="healthy", trial=None, exo_joints=EXO_JOINTS, exo_limits=None, observe_muscles=False,
                 **kw):
        super().__init__(group, trial, **kw)
        self.exo_joints = tuple(exo_joints)
        lim = {**EXO_LIMITS, **(exo_limits or {})}
        self.exo_lim = np.array([float(lim[j]) for j in self.exo_joints])
        self.exo_dofs = np.array([self.P.assist_dof(j) for j in self.exo_joints], int)
        self.observe_muscles = bool(observe_muscles)
        self.action_space = gym.spaces.Box(-self.exo_lim, self.exo_lim, dtype=np.float64)
        self.observation_space = gym.spaces.Box(-np.inf, np.inf, (self._obs_dim(),), np.float64)

    def _obs_dim(self):
        return super()._obs_dim() + (self.nm if getattr(self, "observe_muscles", False) else 0)

    def _obs(self):
        o = super()._obs()
        return np.r_[o, self.d.act[self.P.muscles]] if self.observe_muscles else o

    def _exo_qvel(self):
        return self.d.qvel[self.exo_dofs]

    def _tau_full(self, a):
        tau = np.zeros(self.m.nv)
        np.add.at(tau, self.exo_dofs, a)
        return tau

    def reset(self, seed=None, options=None):
        super().reset(seed=seed if seed is not None else self._seed)
        self._set_posture(self.plan.x0)
        self._unstable = False
        self._record_reset()
        self.k = 0
        # start in equilibrium: activations = the received drive of the first command (no transient)
        q, qd, qdd = self.plan(0.0)
        u, info = self.ctl.command(self.d.qpos, self.d.qvel, q, qd, qdd, None)
        self.d.act[self.P.muscles] = np.clip(info["drive"], 0.0, 1.0)
        mujoco.mj_forward(self.m, self.d)
        return self._obs(), {}

    def step(self, action):
        a = np.clip(np.asarray(action, float).reshape(-1), -self.exo_lim, self.exo_lim)
        tau = self._tau_full(a)
        t = self.k * self.dt
        q, qd, qdd = self.plan(t)
        x, xd = self.ctl.x_of(self.d)
        u, info = self.ctl.command(self.d.qpos, self.d.qvel, q, qd, qdd, tau)
        self._log_step(t, x, q, u, info["drive"], info["slack"], a, xd, info["residual"])
        ok = self._physics(self.ctl.ctrl_of(u, info["drive"]), tau)
        self.k += 1
        self._unstable = not ok
        reward = -self.log["effort"][-1] * self.dt
        terminated = not ok
        truncated = self.k >= self.n_steps
        obs = self._obs() if ok else np.zeros(self.observation_space.shape)
        return obs, reward, terminated, truncated, dict(u=u, drive=info["drive"], slack=info["slack"],
                                                        tau_exo=a, residual=info["residual"])


class DrinkMuscleEnv(_DrinkBase):
    """Voluntary command of every actuator in (P.act order: 63 muscles, 6 trunk, 2 neck; 0-1); the
    impairment stages between it and the muscles; no patient controller."""

    def __init__(self, group="healthy", trial=None, spasticity=None, **kw):
        """spasticity: keyword arguments of impairment.spasticity.SpasticReflex (threshold_deg, mu,
        gain, ...), None = off (default; no parameter is set in this project)."""
        super().__init__(group, trial, **kw)
        na = len(self.P.act)
        self.action_space = gym.spaces.Box(np.zeros(na), np.ones(na), dtype=np.float64)
        self.observation_space = gym.spaces.Box(-np.inf, np.inf, (self._obs_dim(),), np.float64)
        self.reflex = None
        if spasticity:
            from myohemi.impairment.spasticity import SpasticReflex
            self.reflex = SpasticReflex(self.m, **spasticity)

    def _obs_dim(self):
        return super()._obs_dim() + self.nm

    def _obs(self):
        return np.r_[super()._obs(), self.d.act[self.P.muscles]]

    def coupling(self):
        """Mc at the current simulated posture (synergy weights from the state, as in A)."""
        P, d = self.P, self.ctl.d
        d.qpos[:] = self.d.qpos
        d.qvel[:] = self.d.qvel
        mujoco.mj_forward(self.m, d)
        if P.synergy is not None:
            P.Mc = P.Mc0 @ (np.eye(len(P.act)) + P.synergy.matrix(d)[np.ix_(P.act, P.act)])
        return P.Mc

    def received(self, u):
        """Received drive of the muscles: clip(Mc u, 0, 1) (+ spasticity, capped at 1)."""
        drive = np.clip(self.coupling()[:self.nm] @ u, 0.0, 1.0)
        if self.reflex is not None:
            r = np.zeros(self.m.nu)
            r[self.reflex.ids] = self.reflex.excitation(self.m, self.d)
            drive = np.minimum(1.0, drive + r[self.P.muscles])
        return drive

    def reset(self, seed=None, options=None):
        super().reset(seed=seed if seed is not None else self._seed)
        self._set_posture(self.plan.x0)
        mujoco.mj_forward(self.m, self.d)
        if self.reflex is not None:
            self.reflex.reset()
        self._unstable = False
        self._record_reset()
        self.k = 0
        return self._obs(), {}

    def step(self, action):
        u = np.clip(np.asarray(action, float).reshape(-1), 0.0, 1.0)
        t = self.k * self.dt
        q, _, _ = self.plan(t)
        x, xd = self.ctl.x_of(self.d)
        drive = self.received(u)
        self._log_step(t, x, q, u, drive, np.zeros(self.n), np.zeros(0), xd, np.nan)
        ok = self._physics(self.ctl.ctrl_of(u, drive), np.zeros(self.m.nv))
        self.k += 1
        self._unstable = not ok
        terminated = not ok
        truncated = self.k >= self.n_steps
        reward = 0.0
        if ok:
            reward = -float(np.linalg.norm(self.wrist() - self.wrist_plan(self.k * self.dt)))
            if truncated:
                tilt, rim = self.glass_state()
                reward += float(np.linalg.norm(rim) * 1000 < SUCCESS_MM
                                and abs(np.degrees(tilt - self.sip_tilt)) < SUCCESS_TILT_DEG)
        obs = self._obs() if ok else np.zeros(self.observation_space.shape)
        return obs, reward, terminated, truncated, dict(drive=drive)


def gravity_support_policy(env, fraction=0.5, joints=("shoulder_elv",)):
    """bench.assist.GravitySupport(fraction, joints) as an exoskeleton policy tau(obs) for a
    DrinkExoEnv: the law evaluated statically at the observed posture x (obs[:n]) on the env's
    Posture (its model is the simulation model), mapped onto env.exo_joints (others 0)."""
    from myohemi.bench.assist import GravitySupport
    law = GravitySupport(fraction, joints)
    P = env.P
    missing = [j for j in joints if j not in env.exo_joints]
    if missing:
        raise ValueError(f"gravity_support_policy: {missing} are not exoskeleton joints of this env")

    def policy(obs):
        x = np.asarray(obs[:env.n], float)
        P.set(x)
        P.d.act[:] = 0.0
        P.d.ctrl[:] = 0.0
        mujoco.mj_forward(P.m, P.d)
        tau = law(P, x)
        return np.array([tau.get(j, 0.0) for j in env.exo_joints])
    return policy
