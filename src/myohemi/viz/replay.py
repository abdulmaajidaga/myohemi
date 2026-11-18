"""
Replay stage-4 IK results on the MyoArm model (the model MyoSuite renders).

    python -m myohemi.viz.replay S5_12_1              # -> output/renders/S5_12_1.mp4
    python -m myohemi.viz.replay S5_12_1 --live       # MuJoCo viewer on your desktop
    python -m myohemi.viz.replay S5_12_1 --frame 400 --png out.png

Rebuilds the subject's calibrated model (same scaling and marker sites as
the IK run), sets every frame's pose from output/ik4/<group>/<trial>.csv and
draws the real markers (orange) and the model's marker points (teal) so the fit
is visible; MyoArm's own sites (muscle paths) are hidden. The lab
origin sits near table height, so for display only everything is lifted to put
the model's lumbar hinge at MyoSuite's default 1 m height; no data change.
"""
import argparse
import glob
import os

import mujoco
import numpy as np
import pandas as pd

import myohemi.kinematics.ik as ik
from myohemi.kinematics.landmark_angles import subject_gh
from myohemi.utils.config import get_path

MARKER_RGBA = np.array([0.95, 0.55, 0.1, 1.0], dtype=np.float32)    # real markers
SITE_RGBA = np.array([0.08, 0.6, 0.55, 1.0], dtype=np.float32)      # model's marker points
FPS = 50


def load(trial):
    out = get_path("output_dir")
    R = pd.read_csv(os.path.join(out, "ik4", "ik_report.csv"))
    row = R[R.trial == trial]
    if row.empty or row.iloc[0].status != "ok":
        raise SystemExit(f"{trial}: no IK result in output/ik4 (run python -m myohemi.kinematics.ik)")
    g, s = row.iloc[0].group, str(row.iloc[0].subject)
    paths = sorted(glob.glob(os.path.join(get_path(f"data_{g}"), f"{s}_*.csv")))
    trials = ik.load_subject(paths)
    ph = ik._phase()
    rests = []
    for t, M in trials.items():
        r = np.zeros(len(M["WRA"]), bool)
        r[:ph[t + ".csv"][0]] = True
        rests.append(r)
    ghs, _ = subject_gh(list(trials.values()))
    _, kin, _ = ik.calibrate(trials, ghs, rests)
    A = pd.read_csv(os.path.join(out, "ik4", g, trial + ".csv"))
    X = np.zeros((len(A), len(kin.names)))
    for i, c in enumerate(kin.names):
        X[:, i] = A[c].values / 1000.0 if c.startswith("root_t") else np.radians(A[c].values)
    markers = np.stack([trials[trial][mk] for mk in ik.TRACKED], axis=1) / 1000.0
    lift = 1.0 - np.median(X[:, ik.INDEPENDENT.index("root_tz")]) - kin.m.body_pos[
        mujoco.mj_name2id(kin.m, mujoco.mjtObj.mjOBJ_BODY, "root")][2]
    X[:, ik.INDEPENDENT.index("root_tz")] += lift
    markers[..., 2] += lift
    return kin, X, markers, ph[trial + ".csv"]


def add_markers(scene, pts, rgba=MARKER_RGBA, radius=0.008):
    for p in pts:
        if np.isnan(p).any() or scene.ngeom >= scene.maxgeom:
            continue
        mujoco.mjv_initGeom(scene.geoms[scene.ngeom], mujoco.mjtGeom.mjGEOM_SPHERE,
                            np.array([radius, 0, 0]), p, np.eye(3).ravel(), rgba)
        scene.ngeom += 1


def model_sites(kin):
    ids = [mujoco.mj_name2id(kin.m, mujoco.mjtObj.mjOBJ_SITE, "mk_" + mk) for mk in ik.TRACKED]
    return kin.d.site_xpos[ids].copy()


def hide_sites():
    """Hide every model site (muscle paths, old IK sites); markers are drawn explicitly."""
    opt = mujoco.MjvOption()
    opt.sitegroup[:] = 0
    return opt


def camera(kin):
    cam = mujoco.MjvCamera()
    cam.type = mujoco.mjtCamera.mjCAMERA_FREE
    hum = mujoco.mj_name2id(kin.m, mujoco.mjtObj.mjOBJ_BODY, "humerus")
    cam.lookat[:] = kin.d.xpos[hum] + np.array([0.0, 0.0, -0.15])
    thorax = mujoco.mj_name2id(kin.m, mujoco.mjtObj.mjOBJ_BODY, "thorax")
    ant = kin.d.xmat[thorax].reshape(3, 3)[:, 0]
    # front-right three-quarter view of a right arm: azimuth points FROM the camera
    cam.azimuth = np.degrees(np.arctan2(ant[1], ant[0])) + 180.0 + 40.0
    cam.elevation = -12.0
    cam.distance = 1.5
    return cam


def render(trial, out_path, frame=None, width=960, height=720):
    kin, X, markers, phases = load(trial)
    kin.set(X[0])
    cam = camera(kin)
    kin.m.vis.global_.offwidth = max(kin.m.vis.global_.offwidth, width)
    kin.m.vis.global_.offheight = max(kin.m.vis.global_.offheight, height)
    r = mujoco.Renderer(kin.m, height, width)
    frames = [frame] if frame is not None else range(0, len(X), int(200 / FPS))
    imgs, opt = [], hide_sites()
    for f in frames:
        kin.set(X[f])
        r.update_scene(kin.d, camera=cam, scene_option=opt)
        add_markers(r.scene, model_sites(kin), SITE_RGBA, 0.006)
        add_markers(r.scene, markers[f])
        imgs.append(r.render().copy())
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    import imageio
    if frame is not None:
        imageio.imwrite(out_path, imgs[0])
    else:
        imageio.mimwrite(out_path, imgs, fps=FPS, quality=8)
    return out_path


def live(trial):
    import time
    import mujoco.viewer
    kin, X, markers, _ = load(trial)
    kin.set(X[0])
    with mujoco.viewer.launch_passive(kin.m, kin.d) as v:
        cam = camera(kin)
        v.cam.lookat[:], v.cam.azimuth, v.cam.elevation, v.cam.distance = cam.lookat, cam.azimuth, cam.elevation, cam.distance
        v.opt.sitegroup[:] = 0
        f = 0
        while v.is_running():
            kin.set(X[f])
            with v.lock():
                v.user_scn.ngeom = 0
                add_markers(v.user_scn, model_sites(kin), SITE_RGBA, 0.006)
                add_markers(v.user_scn, markers[f])
            v.sync()
            time.sleep(1.0 / 200)
            f = (f + 1) % len(X)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Replay IK on MyoArm")
    ap.add_argument("trial")
    ap.add_argument("--live", action="store_true", help="open the MuJoCo viewer and loop the trial")
    ap.add_argument("--frame", type=int, default=None, help="render one frame (use with --png)")
    ap.add_argument("--png", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    if a.live:
        live(a.trial)
        return
    if a.frame is not None:
        print(render(a.trial, a.png or f"{a.trial}_{a.frame}.png", frame=a.frame))
        return
    print(render(a.trial, a.out or os.path.join(get_path("output_dir"), "renders", a.trial + ".mp4")))


if __name__ == "__main__":
    main()
