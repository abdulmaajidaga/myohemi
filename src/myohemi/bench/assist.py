"""
Exoskeleton assistance laws for the quasi-static test bench.

An assistance law is a callable ``assist(P, x) -> {joint name: torque}`` passed as
``Posture(assist=...)`` (or ``drinking.predict(..., assist=...)``). P is the
controller.posture.Posture, x its independent coordinates (rad, order P.names). The posture
solver evaluates it at every posture it visits (the inner equilibrium and the outer gradient's
finite differences) and re-chooses the posture and the muscle drive given the assistance.

Conventions (all laws):

* Units: N m on hinge joints (N on slide joints; none in the arm).
* Sign: MuJoCo's generalised-force convention (qfrc_applied / qfrc_actuator): a positive torque
  acts to increase the joint angle (shoulder_elv: raise the arm; elbow_flexion: flex). It enters
  the equilibrium beside the actuators, G^T (B a + tau0 + tau_assist - g) = 0, so a torque in the
  direction of the moment the muscles need lowers their drive.
* Joints: the posture's independent coordinates (elv_angle, shoulder_elv, shoulder_rot,
  elbow_flexion, pro_sup; trunk_* and neck_flexion; flexion/deviation when the wrist is free or
  held at neutral). A dependent shoulder-rhythm joint is accepted and acts on its driving
  coordinate through G^T (t * dq_dep/dq_ind); a pinned joint raises ValueError
  (Posture.assist_dof).
* An ideal torque source: no exoskeleton mass, no misalignment, no interaction forces, no
  saturation, no dynamics (quasi-static).
* Contract: the callable runs inside Posture.statics after mj_forward at x with zero activation.
  It may read P.d (the state at x) and call P.G(x); it must not call P.statics or change P.d.
"""
from __future__ import annotations

import numpy as np


class ConstantTorque:
    """Posture-independent joint torques: ConstantTorque({"shoulder_elv": 2.0}) applies +2 N m
    on shoulder_elv (raising the arm) at every posture. Values in N m, sign as in the module
    docstring. Limits: no saturation, no posture dependence."""

    def __init__(self, torques):
        self.torques = {str(k): float(v) for k, v in dict(torques).items()}

    def __call__(self, P, x):
        return dict(self.torques)

    def __repr__(self):
        return f"ConstantTorque({self.torques})"


class GravitySupport:
    """Supplies `fraction` of the gravity moment on the named coordinates at the current posture.

    Definition: tau_k = fraction * (G(x)^T g(x))_k for each named coordinate k, with g the
    model's gravity generalised force (MuJoCo qfrc_bias at zero velocity: the load the actuators
    must hold, as in Posture.statics) and G(x) = Posture.G. The projection onto the independent
    coordinate includes the shoulder-rhythm joints it drives (clavicle, scapula) and every body
    distal to it, including the glass when it is a point mass on the hand
    (seated_model(glass_mass=...), the core model's Drink). For an arm coordinate this is the
    gravity moment of arm + hand + glass (and of the girdle moved by the rhythm) about it; for a
    trunk coordinate it would also contain the trunk, head and arm. fraction = 1 cancels the
    coordinate's gravity term exactly; the passive muscle and tissue forces (tau0) are not
    compensated. Units N m; sign as in the module docstring: qfrc_bias is the force the
    actuators must supply, so for shoulder_elv (gravity lowers the arm) it, and the support, is
    positive, i.e. lifting.

    Limits: only independent coordinates (P.names) are accepted (a dependent joint's own row is
    not the moment about a coordinate); fraction is not bounded (> 1 over-supports, < 0 loads);
    unavailable with the grip extension (a Posture with a grasp: the glass weight acts through
    the contacts, not in qfrc_bias) -- raises NotImplementedError rather than silently leaving
    the glass out. An ideal device: it knows the model's own gravity exactly.
    """

    def __init__(self, fraction, joints=("shoulder_elv",)):
        self.fraction = float(fraction)
        self.joints = tuple(joints)

    def __call__(self, P, x):
        if P.contacts:
            raise NotImplementedError("GravitySupport with a grasp: the glass weight is not in qfrc_bias")
        missing = [j for j in self.joints if j not in P.names]
        if missing:
            raise ValueError(f"GravitySupport: {missing} are not independent coordinates of this Posture")
        if not np.array_equal(P.d.qpos[P.qadr], x):
            raise RuntimeError("GravitySupport must be evaluated inside Posture.statics (P.d not at x)")
        g = P.G(x).T @ P.d.qfrc_bias                # zero velocity: gravity only
        return {j: self.fraction * float(g[P.names.index(j)]) for j in self.joints}

    def __repr__(self):
        return f"GravitySupport({self.fraction:g}, joints={self.joints})"
