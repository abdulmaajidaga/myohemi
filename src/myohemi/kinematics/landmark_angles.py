"""
Stage 3b — joint angles straight from landmarks. No musculoskeletal model, no IK.

    python -m myohemi.kinematics.landmark_angles        # -> output/angles/

Only measured quantities and verified facts are used:
  - lab Z is up (stage-1 audit);
  - the chest plate's CS_1->CS_4 edge runs from the subject's right to left
    (protocol Figure 3; confirmed against the acromion position);
  - the rest period is the frames before the hand-labelled Pick event
    (data/phase_indices; the protocol has 3 s of rest before each task).

Marker names: SA_1/2/3 are assigned by position (preprocess.assign_acromion_by_position;
changes 5 trials where the released names of SA_2 and SA_3 are swapped) and
RU_1-4 likewise (assign_forearm_by_position; mirrored in every right-arm trial).

Landmarks:
  GH   shoulder centre: SCoRE between the humerus cluster (H_1-6) and the
       acromion triad (SA_1-3), pooled over the subject's included trials.
  EJC  elbow centre: midpoint of ELB_L and ELB_M. ELB_M is taken from its
       rigid-body reconstruction in EVERY frame, not only where occluded:
       switching between measured and rebuilt positions put artificial steps
       into the epicondyle line (forearm-rotation change 1.67 deg/frame at the
       switches vs 0.055 elsewhere). A smooth 6-9 mm bias beats steps.
  WJC  wrist centre: midpoint of WRA and WRB.

Reference frame for the arm: GRAVITY-HEADING frame, per trial, at rest —
  Y up (lab Z), Z = subject's right (horizontal, from the plate's across-chest
  edge), X = Y x Z = anterior. It is NOT a thorax anatomical frame: the marker
  set has no thorax landmarks (C7, T8, IJ, PX), so humerothoracic angles in the
  ISB sense cannot be computed without assuming how the plate sits on the
  thorax. Arm angles are therefore relative to gravity and the subject's
  measured heading, and trunk motion is reported separately.

Angles (degrees, per frame):
  trunk_flexion / trunk_lateral / trunk_axial
      rotation of the plate relative to its rest orientation, decomposed in the
      gravity-heading frame as flexion (about Z; + = forward), lateral bending
      (about X; + = towards the right), axial rotation (about Y; + = turning
      left). Signs match the stage-4 model's trunk coordinates. Relative to rest by construction:
      absolute trunk posture is not measurable with this marker set.
  plate_inclination
      measured angle of the plate normal above horizontal (includes however the
      plate is mounted; reported as a measurement, not as trunk posture).
  humerus_elevation
      angle between the humerus long axis (GH -> EJC) and straight down.
  humerus_plane
      direction of the humerus' horizontal projection: 0 = pure abduction
      (lateral), 90 = pure forward flexion. Undefined when elevation ~ 0.
  humerus_axial
      third angle of the ISB Y-X-Y sequence of the ISB humerus frame relative
      to the gravity-heading frame.
  elbow_flexion
      angle between the humerus long axis and the forearm (EJC -> WJC);
      0 = straight arm.
  forearm_pronation
      rotation of the radial->ulnar wrist line (WRA -> WRB; WRA is on the thumb
      side, WRB opposite, per the protocol figure) relative to the
      lateral->medial epicondyle line (ELB_L -> ELB_M), both projected
      perpendicular to the forearm. 0 = parallel = anatomical position (palm
      forward, fully supinated); 90 = neutral (thumb up); 180 = fully pronated.
      Sign for a right arm: pronation carries the radius in front of the ulna,
      turning the radial->ulnar line from medial towards posterior, i.e. a
      negative rotation about the distal forearm axis. Left arms are mirrored.
"""
import argparse
import json
import os
from collections import defaultdict

import numpy as np
import pandas as pd
from scipy.spatial.transform import Rotation

from myohemi.data.audit import list_trials, in_cohort, read_raw, UP
from myohemi.data.preprocess import kabsch, rebuild_marker, assign_acromion_by_position, assign_forearm_by_position
from myohemi.kinematics.functional import CLUSTERS, score
from myohemi.utils.config import get_path


def _unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def _poses(M, names, ref):
    X = np.stack([M[m] for m in names], axis=1)
    out = [kabsch(ref, x) for x in X]
    R = np.array([o[0] for o in out])
    t = np.array([o[1] for o in out])
    rms = np.sqrt(np.mean(np.sum((np.einsum("nij,kj->nki", R, ref) + t[:, None] - X) ** 2, axis=2), axis=1))
    return R, t, rms


def subject_gh(trials):
    """
    Pooled SCoRE for one subject. trials: list of marker dicts (same session).
    Returns (per-trial GH trajectories, info) with leave-one-trial-out spread.
    """
    ref_a = np.stack([trials[0][m] for m in CLUSTERS["acromion"]], axis=1).mean(axis=0)
    ref_h = np.stack([trials[0][m] for m in CLUSTERS["humerus"]], axis=1).mean(axis=0)
    P = [(_poses(M, CLUSTERS["acromion"], ref_a), _poses(M, CLUSTERS["humerus"], ref_h)) for M in trials]
    cat = lambda k, i, skip=None: np.concatenate([p[k][i] for j, p in enumerate(P) if j != skip])
    ca, ch, res, _ = score(cat(0, 0), cat(0, 1), cat(1, 0), cat(1, 1))
    loo = []
    if len(P) > 1:
        for k in range(len(P)):
            c, *_ = score(cat(0, 0, k), cat(0, 1, k), cat(1, 0, k), cat(1, 1, k))
            loo.append(c)
    spread = float(np.max(np.linalg.norm(np.array(loo) - np.mean(loo, axis=0), axis=1))) if loo else float("nan")
    gh = [np.einsum("nij,j->ni", p[0][0], ca) + p[0][1] for p in P]
    return gh, {"gh_resid_rms_mm": float(np.sqrt(np.mean(res ** 2))),
                "gh_loo_spread_mm": spread,
                "acromion_fit_rms_mm": float(max(np.median(p[0][2]) for p in P)),
                "humerus_fit_rms_mm": float(max(np.median(p[1][2]) for p in P))}


def heading_frame(M, rest):
    """Gravity-heading frame (columns X anterior, Y up, Z right) from the plate at rest."""
    across = np.nanmean((M["CS_4"] - M["CS_1"]) + (M["CS_3"] - M["CS_2"]), axis=0)  # right -> left
    right = -across
    right[2] = 0.0
    right = right / np.linalg.norm(right)
    up = UP
    anterior = np.cross(up, right)
    del rest
    return np.column_stack([anterior, up, right])


def plate_rotations(M):
    names = CLUSTERS["thorax"]
    ref = np.stack([M[m] for m in names], axis=1).mean(axis=0)
    R, _, rms = _poses(M, names, ref)
    return R, rms


def trial_angles(M, gh, rest, side="right"):
    """Per-frame angle table for one trial. rest: boolean mask of rest frames."""
    H = heading_frame(M, rest)                          # world <- heading
    ejc = 0.5 * (M["ELB_L"] + M["ELB_M"])
    wjc = 0.5 * (M["WRA"] + M["WRB"])
    hum = _unit(ejc - gh)                               # proximal -> distal
    fore = _unit(wjc - ejc)

    # trunk: plate rotation relative to its mean rest orientation, in the heading frame
    Rp, plate_rms = plate_rotations(M)
    U, _, Vt = np.linalg.svd(Rp[rest].mean(axis=0))
    R_rest = U @ Vt
    rel = np.einsum("ij,njk,lk->nil", H.T, np.einsum("nij,kj->nik", Rp, R_rest), H.T)  # H^T (Rp R_rest^T) H
    # intrinsic Z (flexion, about right), X (lateral bend, about anterior), Y (axial, about up)
    zxy = Rotation.from_matrix(rel).as_euler("ZXY", degrees=True)
    # In this frame (X anterior, Y up, Z right) a positive rotation about Z tips
    # "up" towards POSTERIOR, so flip it: + = forward flexion. (Found when stage 4,
    # whose trunk_forward_lean is + forward by construction, anti-correlated.)
    zxy[:, 0] = -zxy[:, 0]
    cs = np.stack([M[f"CS_{i}"] for i in (1, 2, 3, 4)], axis=1)
    nrm = np.array([np.linalg.svd(c - c.mean(axis=0))[2][-1] for c in cs])
    nrm *= np.sign(nrm @ H[:, 0])[:, None]               # face anterior
    plate_incl = np.degrees(np.arcsin(np.clip(nrm @ UP, -1, 1)))

    # humerus relative to gravity / heading
    hum_h = hum @ H                                      # in heading coords (X ant, Y up, Z right)
    elevation = np.degrees(np.arccos(np.clip(-hum_h[:, 1], -1, 1)))
    plane = np.degrees(np.arctan2(hum_h[:, 0], hum_h[:, 2]))   # 0 = lateral (right), 90 = anterior

    # ISB humerus frame: Y from EJC to GH, X perpendicular to the GH-EL-EM plane (anterior), Z = X x Y
    Yh = -hum
    epi = M["ELB_M"] - M["ELB_L"]                        # lateral -> medial
    Xh = _unit(np.cross(Yh, -epi))                       # right arm: points anterior
    Zh = np.cross(Xh, Yh)
    Rh = np.stack([Xh, Yh, Zh], axis=2)                  # world <- humerus
    Rh_in_H = np.einsum("ji,njk->nik", H, Rh)
    yxy = Rotation.from_matrix(Rh_in_H).as_euler("YXY", degrees=True)
    axial = np.degrees(np.unwrap(np.radians(yxy[:, 2])))
    axial -= 360.0 * np.round(np.mean(axial[rest]) / 360.0)     # rest mean within +-180

    elbow = np.degrees(np.arccos(np.clip(np.sum(hum * fore, axis=1), -1, 1)))
    proj = lambda v: _unit(v - np.sum(v * fore, axis=1)[:, None] * fore)
    a, b = proj(epi), proj(M["WRB"] - M["WRA"])          # lateral->medial vs radial->ulnar
    signed = np.degrees(np.arctan2(np.sum(np.cross(a, b) * fore, axis=1), np.sum(a * b, axis=1)))
    pronation = -signed if side == "right" else signed
    pronation = np.degrees(np.unwrap(np.radians(pronation)))
    pronation -= 360.0 * np.round(np.mean(pronation[rest]) / 360.0)

    return pd.DataFrame({
        "frame": np.arange(len(gh)),
        "trunk_flexion": zxy[:, 0], "trunk_lateral": zxy[:, 1], "trunk_axial": zxy[:, 2],
        "plate_inclination": plate_incl, "plate_fit_rms_mm": plate_rms,
        "humerus_elevation": elevation, "humerus_plane": plane, "humerus_axial": axial,
        "elbow_flexion": elbow, "forearm_pronation": pronation,
    })


def run(out_dir):
    phase = {}
    for g in ("healthy", "stroke"):
        with open(get_path(f"phase_indices_{g}")) as f:
            phase.update(json.load(f))
    by_subject = defaultdict(list)
    for g, folder, p in list_trials():
        if in_cohort(folder, p):
            by_subject[(g, os.path.basename(p).split("_")[0])].append(p)
    rows = []
    for (g, subj), paths in sorted(by_subject.items()):
        Ms, kept = [], []
        for p in paths:
            M = read_raw(p)
            t = os.path.splitext(os.path.basename(p))[0]
            relabel = assign_acromion_by_position(M)
            assign_forearm_by_position(M)          # RU names mirrored on right arms (not used below yet)
            try:
                _, rebuilt, info = rebuild_marker(M)
                M["ELB_M"] = info["pred"]          # rebuilt in every frame (see EJC above)
            except ValueError as e:
                rows.append(dict(group=g, subject=subj, trial=t, status=f"skipped: {e}"))
                continue
            M["_rebuilt"] = rebuilt
            M["_relabel"] = " ".join(f"{k}<-{v}" for k, v in relabel.items())
            Ms.append(M)
            kept.append(t)
        if not Ms:
            continue
        ghs, ginfo = subject_gh(Ms)
        for M, gh, t in zip(Ms, ghs, kept):
            n = len(gh)
            i0 = phase.get(t + ".csv", [None])[0]
            if i0 is None or i0 < 20:
                rows.append(dict(group=g, subject=subj, trial=t, status="skipped: no rest period label"))
                continue
            rest = np.zeros(n, bool)
            rest[:i0] = True
            A = trial_angles(M, gh, rest)
            A["elb_m_rebuilt"] = M["_rebuilt"]
            d = os.path.join(out_dir, g)
            os.makedirs(d, exist_ok=True)
            A.round(4).to_csv(os.path.join(d, t + ".csv"), index=False)
            H = heading_frame(M, rest)
            hand = 0.5 * (M["WRA"] + M["WRB"])[rest].mean(axis=0) - gh[rest].mean(axis=0)
            rows.append(dict(group=g, subject=subj, trial=t, status="ok", rest_frames=int(i0),
                             acromion_relabel=M["_relabel"],
                             hand_anterior_at_rest_mm=round(float(hand @ H[:, 0]), 1),
                             elb_m_rebuilt_pct=round(100 * M["_rebuilt"].mean(), 1),
                             **{k: round(v, 2) for k, v in ginfo.items()}))
    S = pd.DataFrame(rows)
    S.to_csv(os.path.join(out_dir, "trials.csv"), index=False)
    return S


def main(argv=None):
    ap = argparse.ArgumentParser(description="Stage 3b landmark-based joint angles")
    ap.add_argument("--out", default=os.path.join(get_path("output_dir"), "angles"))
    S = run(ap.parse_args(argv).out)
    print(S.status.value_counts().to_string())


if __name__ == "__main__":
    main()
