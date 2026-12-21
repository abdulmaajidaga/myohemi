"""Follow-up to check_inner_math.py. At the solver's optimum x* of one Drink solve:
(1) primal check with the equilibrium as hard (row-scaled) equality constraints and the drive cap as
    inequalities (as tests/test_posture.test_matches_primal_solver, here on the core models);
(2) 1-D scans of J*(x) + J_pas(x) along each free coordinate through x*: one-sided slopes at
    h = 1e-6, 1e-5, 1e-4 rad on both sides vs the envelope gradient (cost_and_grad), to locate kinks;
(3) whether x* sits at a coordinate bound.
    python -m myohemi.analysis.review_r3.check_inner_math2 01_12_1 S1_12_2
"""
import sys, time
import numpy as np
from scipy.optimize import minimize
from myohemi.controller import drinking as dr
from myohemi.controller.posture import A_MAX

def primal_eq(P, x, u_dual, J_dual):
    A, b = P.statics(x)
    sc = 1.0 / np.maximum(np.linalg.norm(A, axis=1), 1e-12)
    As, bs = A * sc[:, None], b * sc
    nm = len(P.muscles)
    off = P.Mc[:nm] - np.eye(nm, len(P.act))
    rows = np.where(np.any(np.abs(off) > 0, axis=1))[0]
    Mr = P.Mc[rows]
    cons = [{"type": "eq", "fun": lambda u: As @ u - bs, "jac": lambda u: As}]
    if len(rows):
        cons.append({"type": "ineq", "fun": lambda u: 1.0 - Mr @ u, "jac": lambda u: -Mr})
    f = lambda u: (P.cost_of(u), P.c * (2 * u + P.w / (1 - u) ** 2))
    out = []
    for u0 in (np.full(len(u_dual), 0.05), np.clip(u_dual + 0.02, 0, 0.9)):
        r = minimize(f, u0, jac=True, method="SLSQP", constraints=cons,
                     bounds=[(0, A_MAX - 1e-3)] * len(u0), options={"maxiter": 2000, "ftol": 1e-13})
        out.append((r.success, r.message, P.cost_of(r.x) - P.cost_of(u_dual), np.abs(r.x - u_dual).max(),
                     np.linalg.norm(A @ r.x - b)))
    return out

def run(trial):
    group = "stroke" if trial.startswith("S") else "healthy"
    task = dr.trial_tasks(group, trial)
    wk = dr.WEAKNESS_PROFILE if group == "stroke" else None
    t0 = time.time()
    res = dr.predict(task, "drink", dr.W_FROZEN, 0.25, trunk_factor=dr.TRUNK_FACTOR_FROZEN, weakness=wk,
                     rim_height=dr.RIM_HEIGHT_FROZEN, neck_deg=dr.NECK_CORE, **dr.deficits(group))
    P, x = res["posture"], res["x"]
    print(f"\n== {group} {trial}: ok={res['ok']} cost={res['cost']:.6f} ({time.time()-t0:.0f}s)")
    print("x* (deg):", dict(zip(P.names, np.round(np.degrees(x), 3))))
    atb = [n for i, n in enumerate(P.names) if P.lo[i] < P.hi[i] and (abs(x[i] - P.lo[i]) < 1e-6 or abs(x[i] - P.hi[i]) < 1e-6)]
    print("free coordinates at a bound:", atb)
    u, J, resid, lam = P.activations(x)
    print("cost check: J*+Jpas =", J + P.passive_load_cost(x), " reported", res["cost"])
    for i, (ok, msg, dJ, du, rr) in enumerate(primal_eq(P, x, u, J)):
        print(f"  primal(eq) start {i}: success={ok} ({msg}); J_primal - J_dual = {dJ:+.2e}; max|u_p - u_d| = {du:.2e}; |Au-b| = {rr:.1e}")
    _, g, _ = P.cost_and_grad(x)
    F = lambda v: P.activations(v)[1] + P.passive_load_cost(v)
    F0 = F(x)
    for i, n in enumerate(P.names):
        if P.lo[i] == P.hi[i]:
            continue
        e = np.eye(len(x))[i]
        sl = []
        for h in (1e-6, 1e-5, 1e-4):
            sl.append(((F(x + h * e) - F0) / h, (F0 - F(x - h * e)) / h))
        print(f"  {n:22s} env {g[i]:+.4f} | right/left slopes h=1e-6 {sl[0][0]:+.4f}/{sl[0][1]:+.4f}  "
              f"1e-5 {sl[1][0]:+.4f}/{sl[1][1]:+.4f}  1e-4 {sl[2][0]:+.4f}/{sl[2][1]:+.4f}")
    # dense scan along the worst coordinate
    k = int(np.argmax(np.abs(g - np.array([(F(x + 1e-5 * e) - F(x - 1e-5 * e)) / 2e-5 if P.lo[j] < P.hi[j] else g[j]
                                           for j, e in enumerate(np.eye(len(x)))]))))
    ts = np.linspace(-2e-3, 2e-3, 21)
    vals = [F(x + t * np.eye(len(x))[k]) - F0 for t in ts]
    print(f"  scan along {P.names[k]} (rad, dJ):", " ".join(f"{t:+.4f}:{v:+.2e}" for t, v in zip(ts, vals)))
    # SLSQP KKT check: projected gradient of the Lagrangian is what SLSQP sees; report |g| on free coords
    print("  |env grad| on free coords:", np.round(np.abs(g[P.lo < P.hi]), 4))

if __name__ == "__main__":
    for t in sys.argv[1:]:
        run(t)
