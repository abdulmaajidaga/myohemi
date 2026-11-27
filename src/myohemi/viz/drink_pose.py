"""
Render a predicted task-defined Drink posture with the glass, the lips and the wrists drawn
(decision.md 13): side, front and three-quarter close-ups side by side.

    MUJOCO_GL=osmesa python -m myohemi.viz.drink_pose 01_12_1 --rim 50 [--group healthy]
    # -> output/renders/drink_sip_<trial>_rim<mm>.png

Glass: translucent blue cylinder (rim `--rim` mm above the MCP line along its axis);
red: the lips (mouth site); yellow: predicted wrist; green: measured wrist (the trial's
wrist in the chair frame, as the old wrist target; the model's torso is generic, so it
can sit off the model's arm even when the arm posture matches).
"""
from __future__ import annotations

import argparse
import os

import mujoco
import numpy as np

from myohemi.controller import drinking as dr
from myohemi.controller.effort import effort_weights
from myohemi.controller.posture import GLASS_HEIGHT, GLASS_RADIUS, Posture
from myohemi.utils.config import get_path


def render(group, trial, rim_m, out=None, width=960, height=720, weakness=None, free_wrist=False):
    import imageio
    task = dr.trial_tasks(group, trial)
    r = dr.predict(task, "drink", dr.W_FROZEN, 0.25, trunk_factor=dr.TRUNK_FACTOR_FROZEN, rim_height=rim_m,
                   weakness=weakness, free_wrist=free_wrist)
    m = r["model"]
    P = Posture(m, w=dr.W_FROZEN, free_wrist=free_wrist, weights=effort_weights(m, "pcsa", dr.TRUNK_FACTOR_FROZEN))
    A, u = P.glass_axis(r["x"])
    mujoco.mj_forward(m, P.d)
    mouth = P.d.site_xpos[P.mouth].copy()
    wrist = P.wrist(r["x"])
    mujoco.mj_forward(m, P.d)
    m.vis.global_.offwidth, m.vis.global_.offheight = width, height
    rend = mujoco.Renderer(m, height, width)
    zx = np.cross(u, [1.0, 0, 0]) if abs(u[0]) < 0.9 else np.cross(u, [0, 1.0, 0])
    zx /= np.linalg.norm(zx)
    R = np.c_[zx, np.cross(u, zx), u]
    imgs = []
    for az in (0, 90, 45):
        cam = mujoco.MjvCamera()
        cam.lookat[:] = mouth + [-0.08, -0.05, -0.08]
        cam.distance, cam.azimuth, cam.elevation = 0.65, az, -5
        rend.update_scene(P.d, cam)
        sc = rend.scene

        def add(kind, size, pos, mat, rgba):
            g = sc.geoms[sc.ngeom]
            mujoco.mjv_initGeom(g, kind, np.asarray(size, float), np.asarray(pos, float),
                                np.asarray(mat, float).ravel(), np.asarray(rgba, np.float32))
            sc.ngeom += 1
        add(mujoco.mjtGeom.mjGEOM_CYLINDER, [GLASS_RADIUS, GLASS_HEIGHT / 2, 0], A + u * (rim_m - GLASS_HEIGHT / 2), R,
            [0.6, 0.8, 1.0, 0.45])
        add(mujoco.mjtGeom.mjGEOM_SPHERE, [0.008, 0, 0], mouth, np.eye(3), [1, 0, 0, 1])
        add(mujoco.mjtGeom.mjGEOM_SPHERE, [0.010, 0, 0], task["phases"]["drink"]["target"], np.eye(3), [0, 1, 0, 1])
        add(mujoco.mjtGeom.mjGEOM_SPHERE, [0.010, 0, 0], wrist, np.eye(3), [1, 1, 0, 1])
        imgs.append(rend.render().copy())
    tag = "_wristfree" if free_wrist else ""
    out = out or os.path.join(get_path("output_dir"), "renders", f"drink_sip_{trial}_rim{1000 * rim_m:g}{tag}.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    imageio.imwrite(out, np.concatenate(imgs, axis=1))
    return out, r


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("trial")
    ap.add_argument("--rim", type=float, default=50.0, help="rim height above the MCP line, mm")
    ap.add_argument("--group", default="healthy")
    ap.add_argument("--free-wrist", action="store_true", help="free wrist (default: pinned at neutral)")
    a = ap.parse_args(argv)
    out, r = render(a.group, a.trial, a.rim / 1000.0, free_wrist=a.free_wrist)
    meas = dr.trial_tasks(a.group, a.trial)["phases"]["drink"]["measured"]
    print(out, "ok", r["ok"], "task error mm %.3g" % r["wrist_error_mm"])
    for k, v in r["pred"].items():
        print(f"  {k:24s} pred {v:7.1f}   meas {meas[k]:7.1f}" if k in meas else f"  {k:24s} pred {v:7.1f}")


if __name__ == "__main__":
    main()
