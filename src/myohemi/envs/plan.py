"""
Design B (notes/design_B.md): the dynamic model and the movement plan of the drinking episode.

* **Model** (`dynamic_model`): the seated model A solves at the sip (drinking.predict, phase
  "drink": neck hinge, 0.25 kg glass point mass, per-subject arm scaling, Dewald weakness for the
  stroke group), with two edits for simulation only, both recorded in notes/decision.md §16:
  - the finger joints (Posture.PINNED minus the wrist) are **welded**: deleted from the spec, so
    the finger bodies are rigid at 0, exactly A's pinned value. A deleted joint carries no
    generalised force, so nothing is injected into the free coordinates (checked: the statics
    (A, c) of the welded model equal A's to round-off, tests/test_envs.py);
  - **contacts disabled** (mjDSBL_CONTACT): A has no contact between bodies either (the hand at
    the lips would otherwise touch the head meshes).
  The physics timestep stays MyoArm's own (0.002 s, Euler).
* **Plan** (`plan_for_trial`): A's Pick and sip solutions for the trial (drinking.predict with the
  bench's core configuration, bench.runner.model_kwargs), cached under
  output/envs/_plans/<code version>/. The Pick model has no neck (head fixed neutral): its neck
  angle is 0. Movement: minimum jerk in joint space from Pick to the sip in T seconds, then the sip
  held (`MinJerkPlan`).
* **Duration T** (`movement_duration`): the healthy cohort's mean Pick -> Drink time from the
  hand-labelled data/phase_indices at the IK frame rate (200 Hz, data.audit.FS: the IK solves
  every marker frame). Mean over the 18 healthy subjects' means (52 trials): 1.576 s. Healthy
  data only: no patient timing enters the model.
"""
from __future__ import annotations

import hashlib
import os
import pickle
from collections import defaultdict

import mujoco
import numpy as np

from myohemi.controller.posture import PINNED, WRIST_JOINTS
from myohemi.utils.config import get_path

PLAN_VERSION = "plan-v1"        # bump when the plan's content (not the solver) changes


# ------------------------------------------------------------------ duration
def movement_duration(group="healthy"):
    """(mean Pick -> Drink time in s over the cohort's subject means, n subjects, n trials).
    Frames from data/phase_indices (hand-labelled), converted at data.audit.FS = 200 Hz."""
    import myohemi.kinematics.ik as ik
    from myohemi.controller.drinking import PHASES, cohort_trials
    from myohemi.data.audit import FS
    labels = ik._phase()
    per = defaultdict(list)
    for t in cohort_trials(group):
        f = labels[t + ".csv"]
        per[t.split("_")[0]].append((f[PHASES["drink"]] - f[PHASES["pick"]]) / FS)
    means = [np.mean(v) for v in per.values()]
    return float(np.mean(means)), len(means), sum(len(v) for v in per.values())


# ------------------------------------------------------------------ model
def dynamic_model(s_upper, s_fore, group, glass_mass=0.25):
    """Compiled simulation model (see module docstring) and the strength factors applied (None for
    the healthy group). The weakness factors are fitted on the unwelded sip model exactly as
    drinking.predict does, then applied to the welded one (same actuators)."""
    from myohemi.bench.runner import model_kwargs
    from myohemi.models.myoarm import rescale_length_ranges
    from myohemi.models.seated import seated_model, seated_spec
    kw = model_kwargs(group, "linear")
    spec = seated_spec(s_upper, s_fore, glass_mass=glass_mass, neck=True)
    pinned = [j for j in PINNED if j not in WRIST_JOINTS]
    for j in pinned:
        spec.delete(spec.joint(j))
    m = spec.compile()
    if s_upper != 1.0 or s_fore != 1.0:
        rescale_length_ranges(m)
    f = None
    if kw["weakness"] is not None:
        from myohemi.impairment.strength import apply_strength, fit_strength
        ref = seated_model(s_upper, s_fore, glass_mass=glass_mass, neck=True)
        f = fit_strength(ref, profile=kw["weakness"])[0]
        apply_strength(m, f)
    m.opt.disableflags |= int(mujoco.mjtDisableBit.mjDSBL_CONTACT)
    return m, f


def patient_posture(m, group, assist=None):
    """The Posture of A's sip for this group (drinking.predict's configuration at the sip: frozen
    w and trunk factor, PCSA effort weights, the group's coupling deficits, the drive cap), with
    the wrist free (it is a tracked coordinate in B; A holds it at neutral at the sip, which
    changes only the outer bounds, not the inner problem)."""
    from myohemi.bench.runner import model_kwargs
    from myohemi.controller import drinking as D
    from myohemi.controller.effort import effort_weights
    from myohemi.controller.posture import Posture
    kw = model_kwargs(group, "linear")
    return Posture(m, w=D.W_FROZEN, free_wrist=True, weights=effort_weights(m, "pcsa", kw["trunk_factor"]),
                   coupling=D.coupling_matrix_for(m, kw.get("cocontraction")), synergy=kw.get("synergy"),
                   assist=assist, drive_cap=True)


# ------------------------------------------------------------------ plan
def _plan_file(group, trial, assist):
    from myohemi.bench.runner import code_version, model_kwargs
    key = repr((sorted(model_kwargs(group, "linear").items()), repr(assist), PLAN_VERSION))
    h = hashlib.sha1(key.encode()).hexdigest()[:10]
    return os.path.join(get_path("output_dir"), "envs", "_plans", code_version(), f"{group}_{trial}_{h}.pkl")


def plan_for_trial(group, trial, assist=None, verbose=False):
    """A's Pick and sip solutions for one trial: dict(pick=..., drink=..., s_upper, s_fore), each
    phase dict(names, x (rad), u, ok, cost, residual). Cached (see module docstring); assist: a
    bench.assist law evaluated statically (A re-solves both postures under it), None = none."""
    path = _plan_file(group, trial, assist)
    if os.path.exists(path):
        with open(path, "rb") as fh:
            return pickle.load(fh)
    from myohemi.bench.runner import model_kwargs
    from myohemi.controller import drinking as D
    task = D.trial_tasks(group, trial)
    out = dict(group=group, trial=trial, s_upper=float(task["s_upper"]), s_fore=float(task["s_fore"]),
               assist=repr(assist))
    for phase in ("pick", "drink"):
        if verbose:
            print(f"plan: solving A's {phase} posture for {group} {trial}", flush=True)
        r = D.predict(task, phase, D.W_FROZEN, 0.25, assist=assist, **model_kwargs(group, "linear"))
        out[phase] = dict(names=tuple(r["names"]), x=np.asarray(r["x"]), u=np.asarray(r["u"]), ok=bool(r["ok"]),
                          cost=float(r["cost"]), residual=float(r["residual"]))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "wb") as fh:
        pickle.dump(out, fh)
    os.replace(tmp, path)
    return out


def endpoints(plan, names):
    """(x_start, x_end) in the order `names` from a plan_for_trial dict; coordinates missing from
    a phase (the neck at Pick) are 0."""
    def vec(ph):
        d = dict(zip(plan[ph]["names"], plan[ph]["x"]))
        return np.array([d.get(n, 0.0) for n in names])
    return vec("pick"), vec("drink")


class MinJerkPlan:
    """Minimum-jerk path from x0 to x1 in T s (Flash & Hogan 1985, in joint space), then x1 held.
    q = x0 + (x1 - x0) p(tau), p = 10 tau^3 - 15 tau^4 + 6 tau^5, tau = t / T."""

    def __init__(self, x0, x1, T, hold=1.0):
        self.x0, self.x1 = np.asarray(x0, float), np.asarray(x1, float)
        self.T, self.hold = float(T), float(hold)
        self.duration = self.T + self.hold

    def phase(self, t):
        return float(np.clip(t / self.T, 0.0, 1.0)) if self.T > 0 else 1.0

    def __call__(self, t):
        """(q, qd, qdd) at time t."""
        dx = self.x1 - self.x0
        if self.T <= 0 or t >= self.T:
            return self.x1.copy(), np.zeros_like(dx), np.zeros_like(dx)
        s = max(t, 0.0) / self.T
        p = 10 * s ** 3 - 15 * s ** 4 + 6 * s ** 5
        dp = (30 * s ** 2 - 60 * s ** 3 + 30 * s ** 4) / self.T
        ddp = (60 * s - 180 * s ** 2 + 120 * s ** 3) / self.T ** 2
        return self.x0 + dx * p, dx * dp, dx * ddp
