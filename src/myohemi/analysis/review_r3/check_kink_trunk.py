"""Hypothesis test for the kinks found by check_inner_math2.py: at the Drink optimum the trunk (and neck)
torque actuators of at least one antagonist pair are both (numerically) off, i.e. the solver parks a
coordinate where passive tissue alone balances the load, because the reserve term w*u/(1-u) has slope
w > 0 at u = 0 (L1-like) while J_pas charges passive moments quadratically. Re-solves from the x* printed
by check_inner_math2.py (one start each), then prints the torque-actuator commands, the shadow prices
(multipliers) of the trunk/neck equations and the passive vs gravity moments on those coordinates.
    python -m myohemi.analysis.review_r3.check_kink_trunk
"""
import numpy as np, mujoco
from myohemi.controller import drinking as dr

XSTAR = {
 "01_12_1": dict(trunk_forward_lean=-4.603, trunk_lateral_lean=-5.805, trunk_axial_rotation=-11.422, elv_angle=66.43,
                 shoulder_elv=74.538, shoulder_rot=41.575, elbow_flexion=126.023, pro_sup=-11.427, neck_flexion=21.153),
 "S1_12_2": dict(trunk_forward_lean=-6.212, trunk_lateral_lean=-19.75, trunk_axial_rotation=-5.078, elv_angle=61.207,
                 shoulder_elv=65.044, shoulder_rot=41.322, elbow_flexion=135.487, pro_sup=-4.1, neck_flexion=38.279),
}
for trial, x0 in XSTAR.items():
    group = "stroke" if trial.startswith("S") else "healthy"
    task = dr.trial_tasks(group, trial)
    wk = dr.WEAKNESS_PROFILE if group == "stroke" else None
    res = dr.predict(task, "drink", dr.W_FROZEN, 0.25, trunk_factor=dr.TRUNK_FACTOR_FROZEN, weakness=wk,
                     rim_height=dr.RIM_HEIGHT_FROZEN, neck_deg=dr.NECK_CORE, starts=[x0], **dr.deficits(group))
    P, x, u = res["posture"], res["x"], res["u"]
    m = P.m
    print(f"\n== {group} {trial}: ok={res['ok']} cost={res['cost']:.6f}; x* moved by "
          f"{np.abs(np.degrees(x[:9]) - np.array(list(x0.values()))).max():.3f} deg")
    names = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, i) for i in P.act]
    for k, n in enumerate(names):
        if n and (n.startswith("trunk") or n.startswith("neck")):
            print(f"   {n:22s} command u = {u[k]:.3e}")
    A, b = P.statics(x)
    _, J, resid, lam = P.activations(x, (A, b))
    for i, n in enumerate(P.names[:3] + (P.names[8],)):
        k = list(P.names).index(n)
        print(f"   {n:22s} multiplier {lam[k]:+.3e}   required generalised force b = {b[k]:+.3f} N m")
    q = np.array([x[i] for i in P.passive_ind])
    print("   passive tissue torques (trunk fwd, lat, axial, neck):", np.round(P.passive_torques(q), 3))
    # threshold: an actuator i turns on when s_i = (A^T lam)_i exceeds c_i * w
    s = A.T @ lam
    for k, n in enumerate(names):
        if n and (n.startswith("trunk") or n.startswith("neck")):
            print(f"   {n:22s} s_i/(c_i w) = {s[k] / (P.c[k] * P.w):+.3f}  (>1 means active)")
