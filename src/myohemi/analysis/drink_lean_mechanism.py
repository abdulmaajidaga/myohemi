import os
from concurrent.futures import ProcessPoolExecutor
import numpy as np, mujoco
import myohemi.controller.drinking as D
_last = {}
class Cap(D.Posture):
    def __init__(self, *a, **k):
        super().__init__(*a, **k); _last["P"] = self
D.Posture = Cap

def one(args):
    trial, lean = args
    task = D.trial_tasks("stroke", trial)
    fix = None if lean is None else {"trunk_lateral_lean": lean}
    r = D.predict(task, "drink", D.W_FROZEN, 0.25, trunk_factor=D.TRUNK_FACTOR_FROZEN, weakness=D.WEAKNESS_PROFILE,
                  rim_height=D.RIM_HEIGHT_FROZEN, fix=fix, **D.DEFICITS["stroke"])
    P = _last["P"]; m, d, x = P.m, P.d, r["x"]
    P.set(x); mujoco.mj_forward(m, d)
    S = P.synergy
    a, cost, res, lam = P.activations(x)
    u = np.zeros(m.nu); u[P.act] = a
    w = S.weights(d); effort = float(w @ u / S.W)
    dofs = [m.jnt_dofadr[j] for j in S.gh]
    A = np.stack([d.xaxis[j] for j in S.gh], axis=1)
    g = d.qfrc_bias[dofs] @ np.linalg.pinv(A)            # moment the muscles must supply (world, Nm)
    ax = S.abduction_axis(d)
    h = d.xpos[S.ulna] - d.xpos[S.humerus]; h /= np.linalg.norm(h)
    return trial, "free" if lean is None else lean, r["pred"]["trunk_lateral"], effort, g @ ax, g @ h, np.linalg.norm(g)

if __name__ == "__main__":
    args = [(t, l) for t in ("S11_12_1", "S4_12_1") for l in (None, 0.0)]
    with ProcessPoolExecutor(4, initializer=D._one_thread) as ex:
        for row in ex.map(one, args):
            print("%-9s lean_set %-4s lean %6.1f  synergy effort %.3f  load about elevation axis %6.2f Nm, about humerus axis %6.2f, |total| %5.2f" % row)
