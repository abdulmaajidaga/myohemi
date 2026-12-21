"""Independent checks of Eq. 1 (methods.tex): (1) the dual solution equals a direct primal solve of
the same problem; (2) the envelope-theorem gradient used by the outer SLSQP equals central finite
differences of J*(x) + J_pas(x); (3) the inner optimum is unique (strict convexity: a second primal
solve from a different start reaches the same u). Core stroke model (Dewald weakness, PostureSynergy
k=0.891, co-contraction 0.25, drive cap on), at the sip of one patient trial and at 3 perturbed
postures; also the healthy model. Reads data/ read-only. One sip solve per model (~1-3 min).

    python -m myohemi.analysis.review_r3.check_inner_math S1_12_1 01_12_1
"""
import sys, time
import numpy as np
from scipy.optimize import minimize
from myohemi.controller import drinking as dr
from myohemi.controller.posture import A_MAX

def primal_check(P, x, u_dual, J_dual, seed):
    A, b = P.statics(x)                      # also sets P.Mc at x
    from myohemi.controller.posture import RHO
    nm = len(P.muscles)
    off = P.Mc[:nm] - np.eye(nm, len(P.act))
    rows = np.where(np.any(np.abs(off) > 0, axis=1))[0]
    Mr = P.Mc[rows]
    def f(u):
        r = b - A @ u
        return P.cost_of(u) + RHO * r @ r
    def g(u):
        return P.c * (2 * u + P.w / (1 - u) ** 2) - 2 * RHO * A.T @ (b - A @ u)
    rng = np.random.default_rng(seed)
    out = []
    for u0 in (np.full(len(u_dual), 0.02), np.clip(u_dual + 0.05 * rng.random(len(u_dual)), 0, 0.5)):
        cons = [{"type": "ineq", "fun": lambda u: 1.0 - Mr @ u, "jac": lambda u: -Mr}] if len(rows) else []
        r = minimize(f, u0, jac=g, method="SLSQP", bounds=[(0, A_MAX - 1e-6)] * len(u0), constraints=cons,
                     options={"maxiter": 3000, "ftol": 1e-14})
        out.append((r.success, f(r.x), np.abs(r.x - u_dual).max(), (Mr @ r.x).max() if len(rows) else np.nan))
    return out

def run(group, trial):
    task = dr.trial_tasks(group, trial)
    wk = dr.WEAKNESS_PROFILE if group == "stroke" else None
    t0 = time.time()
    res = dr.predict(task, "drink", dr.W_FROZEN, 0.25, trunk_factor=dr.TRUNK_FACTOR_FROZEN, weakness=wk,
                     rim_height=dr.RIM_HEIGHT_FROZEN, neck_deg=dr.NECK_CORE, **dr.deficits(group))
    P, x = res["posture"], res["x"]
    print(f"\n== {group} {trial}: ok={res['ok']} cost={res['cost']:.5f} residual={res['residual']:.2e} "
          f"({time.time()-t0:.0f}s); coords={P.names}")
    rng = np.random.default_rng(1)
    free = np.where(P.lo < P.hi)[0]
    for k, xk in enumerate([x] + [np.clip(x + np.radians(rng.normal(0, 3, len(x))) * (P.lo < P.hi), P.lo, P.hi)
                                   for _ in range(3)]):
        u, J, resid, lam = P.activations(xk)
        cap = getattr(P, "cap_info", {})
        pc = primal_check(P, xk, u, J, k)
        J2, g, _ = P.cost_and_grad(xk)
        F = lambda v: P.activations(v)[1] + P.passive_load_cost(v)
        h = 1e-5
        fd = np.array([(F(xk + e * h) - F(xk - e * h)) / (2 * h) if P.lo[i] < P.hi[i] else 0.0
                       for i, e in enumerate(np.eye(len(xk)))])
        rel = np.abs(g - fd)[free].max() / max(np.abs(fd[free]).max(), 1e-12)
        print(f" posture {k}: J*={J:.6f} resid={resid:.1e} cap_active={cap.get('active')} "
              f"maxdrive_uncapped={cap.get('max_drive_uncapped', np.nan):.3f}")
        for i, (ok, fp, du, md) in enumerate(pc):
            print(f"   primal start {i}: success={ok} J_primal-J_dual={fp - J:+.2e} max|u_p-u_d|={du:.2e} max drive={md:.4f}")
        print(f"   gradient: max|g| {np.abs(g[free]).max():.4f}; max|g-fd| {np.abs(g - fd)[free].max():.2e} "
              f"(relative {rel:.2e}); per coord |g-fd|: " + " ".join(f"{n}:{abs(g[i]-fd[i]):.1e}"
                                                             for i, n in enumerate(P.names) if P.lo[i] < P.hi[i]))

if __name__ == "__main__":
    for t in sys.argv[1:] or ["S1_12_1", "01_12_1"]:
        run("stroke" if t.startswith("S") else "healthy", t)
