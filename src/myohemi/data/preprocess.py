"""
Stage 2 — pre-processing. Raw markers in, raw markers out, plus rebuilt ELB_M.

No filtering (stage 1 audit: the data are already smooth; 6 Hz low-pass changes
markers by 0.01 mm). No interpolation. The only gaps in the data are in ELB_M
(medial epicondyle, occluded by the body), and those are filled by rigid-body
reconstruction, never by interpolation:

  ELB_M is on the humerus, as are ELB_L and the H_1-6 upper-arm cluster. In the
  frames where ELB_M is visible, its position is expressed in the frame of that
  7-marker rigid body; in the frames where it is missing, that local position
  is mapped back through the rigid body's pose (least-squares fit, Kabsch).

Every rebuilt frame is flagged, and a trial with too few visible ELB_M frames
to learn the local position is reported instead of guessed.
"""
import numpy as np

from myohemi.data.audit import read_raw  # noqa: F401  (re-exported: the raw reader)

HUMERUS_BODY = ["ELB_L", "H_1", "H_2", "H_3", "H_4", "H_5", "H_6"]
MIN_VISIBLE_FRAMES = 50          # 0.25 s at 200 Hz


def kabsch(A, B):
    """Rigid transform (R, t) minimising |R @ A_i + t - B_i| over corresponding rows."""
    ca, cb = A.mean(axis=0), B.mean(axis=0)
    U, _, Vt = np.linalg.svd((A - ca).T @ (B - cb))
    D = np.diag([1.0, 1.0, np.sign(np.linalg.det(Vt.T @ U.T))])
    R = Vt.T @ D @ U.T
    return R, cb - R @ ca


def cluster_poses(M, body, ref):
    """Per-frame (R, t) taking the reference body configuration onto each frame."""
    X = np.stack([M[m] for m in body], axis=1)            # (n, k, 3)
    Rs, ts = [], []
    for frame in X:
        R, t = kabsch(ref, frame)
        Rs.append(R)
        ts.append(t)
    return np.array(Rs), np.array(ts)


def rebuild_marker(M, target="ELB_M", body=HUMERUS_BODY, fit_frames=None):
    """
    Rebuild `target` from a rigid body of always-visible markers.

    fit_frames: boolean mask of frames allowed to learn the local position
    (default: every frame where target is visible). Exposed for validation.
    Returns (positions (n, 3), rebuilt_mask (n,), info dict).
    """
    tgt = M[target]
    visible = ~np.isnan(tgt).any(axis=1)
    learn = visible if fit_frames is None else (visible & fit_frames)
    if any(np.isnan(M[m]).any() for m in body):
        raise ValueError(f"rigid-body markers {body} must be complete")
    if learn.sum() < MIN_VISIBLE_FRAMES:
        raise ValueError(f"{target} visible in only {learn.sum()} usable frames "
                         f"(< {MIN_VISIBLE_FRAMES}); cannot learn its position on the body")
    X = np.stack([M[m] for m in body], axis=1)
    ref = X[learn].mean(axis=0)                             # mean body shape
    Rs, ts = cluster_poses(M, body, ref)
    # target in the reference body frame, averaged over learning frames
    local = np.einsum("nji,nj->ni", Rs[learn], tgt[learn] - ts[learn])   # R^T (p - t)
    p_local = np.median(local, axis=0)
    pred = np.einsum("nij,j->ni", Rs, p_local) + ts
    out = tgt.copy()
    out[~visible] = pred[~visible]
    body_rms = np.sqrt(np.mean(np.linalg.norm(
        np.einsum("nij,kj->nki", Rs, ref) + ts[:, None, :] - X, axis=2) ** 2))
    return out, ~visible, {
        "learn_frames": int(learn.sum()),
        "local_spread_mm": float(np.median(np.linalg.norm(local - p_local, axis=1))),
        "body_fit_rms_mm": float(body_rms),
        "pred": pred,
    }


def assign_acromion_by_position(M, rest_frames=100):
    """
    Rename SA_1/SA_2/SA_3 by where they sit, not by their released names.

    Rule (protocol Figure 3, confirmed on the data): at rest, in a body frame
    with up = gravity (lab Z) and anterior from the chest plate's across-chest
    edge, the most ANTERIOR marker is SA_2 and the most POSTERIOR is SA_1; the
    remaining one, on top of the shoulder, is SA_3. Front/back is used rather
    than height because SA_1 and SA_3 are nearly level (height order flips in
    12 trials and SA_1/SA_2 in 18, with no change in front/back).

    In the released data 111 of 116 trials already satisfy this; the other five
    (03_12_2, 03_12_4, 04_12_4, 06_12_2, 06_12_4) carry SA_2 and SA_3 swapped.
    Returns the mapping applied, {new_name: old_name}, empty if none.
    """
    m = lambda k: np.nanmedian(M[k][:rest_frames], axis=0)
    across = (m("CS_4") - m("CS_1")) + (m("CS_3") - m("CS_2"))   # subject right -> left
    right = -across
    right[2] = 0.0
    right /= np.linalg.norm(right)
    anterior = np.cross(np.array([0.0, 0.0, 1.0]), right)
    names = ["SA_1", "SA_2", "SA_3"]
    a = {k: m(k) @ anterior for k in names}
    front, back = max(a, key=a.get), min(a, key=a.get)
    top = next(k for k in names if k not in (front, back))
    mapping = {"SA_2": front, "SA_1": back, "SA_3": top}
    if all(new == old for new, old in mapping.items()):
        return {}
    moved = {new: M[old].copy() for new, old in mapping.items()}
    M.update(moved)
    return {new: old for new, old in mapping.items() if new != old}


def assign_forearm_by_position(M):
    """
    Rename RU_1-4 by where they sit, so that (as in the protocol figure, palm
    forward) RU_2 (distal) and RU_1 (proximal) are on the thumb side, with WRA,
    and RU_3 (distal) and RU_4 (proximal) on the other side, with WRB.

    "Side" = position along the WRA -> WRB line, measured perpendicular to the
    forearm (ELB_L -> wrist centre); "distal" = nearer the wrist centre. In the
    released data the names already match in the 30 left-arm trials and are
    mirrored in all 86 right-arm trials (the cluster's names follow the cluster,
    not the anatomy); margins are 26-64 mm either way. Returns {new: old}.
    """
    wj = 0.5 * (M["WRA"] + M["WRB"])
    ax = wj - M["ELB_L"]
    ax /= np.linalg.norm(ax, axis=1, keepdims=True)
    rw = M["WRB"] - M["WRA"]
    rw -= np.sum(rw * ax, axis=1, keepdims=True) * ax
    rw /= np.linalg.norm(rw, axis=1, keepdims=True)
    names = ["RU_1", "RU_2", "RU_3", "RU_4"]
    side = {k: np.median(np.sum((M[k] - wj) * rw, axis=1)) for k in names}       # + = WRB side
    dist = {k: np.median(np.linalg.norm(M[k] - wj, axis=1)) for k in names}
    thumb = sorted(names, key=side.get)[:2]
    other = [k for k in names if k not in thumb]
    mapping = {"RU_2": min(thumb, key=dist.get), "RU_1": max(thumb, key=dist.get),
               "RU_3": min(other, key=dist.get), "RU_4": max(other, key=dist.get)}
    if all(new == old for new, old in mapping.items()):
        return {}
    moved = {new: M[old].copy() for new, old in mapping.items()}
    M.update(moved)
    return {new: old for new, old in mapping.items() if new != old}


def load_trial(path):
    """Raw markers with ELB_M rebuilt. Returns (markers dict, rebuilt mask, info)."""
    M = read_raw(path)
    M["ELB_M"], rebuilt, info = rebuild_marker(M)
    info.pop("pred")
    return M, rebuilt, info
