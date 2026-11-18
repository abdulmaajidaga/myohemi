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


SWAP_CLUSTERS = {
    "acromion": ["SA_1", "SA_2", "SA_3"],
    "thorax": ["CS_1", "CS_2", "CS_3", "CS_4"],
    "forearm": ["RU_1", "RU_2", "RU_3", "RU_4"],
    "humerus": ["H_1", "H_2", "H_3", "H_4", "H_5", "H_6"],
}
SWAP_MIN_GAIN_MM = 5.0     # relabel only if it improves the shape match by this much
SWAP_MAX_RESID_MM = 3.0    # ... and leaves the cluster matching the reference this closely


def _shape(M, names):
    from itertools import combinations
    X = np.nanmedian(np.stack([M[m] for m in names], axis=1), axis=0)
    return np.array([np.linalg.norm(X[i] - X[j]) for i, j in combinations(range(len(names)), 2)])


def fix_label_swaps(trials):
    """
    Detect and undo whole-trial marker label swaps within a subject's session.

    trials: {name: marker dict} for one subject (markers not re-attached between
    trials). For each cluster, the reference is the trial whose shape agrees best
    with the others; any trial whose labels permuted onto the reference shape
    match it far better than as labelled is relabelled in place.
    Found in the released data: SA_2 <-> SA_3 in 03_12_3, 04_12_4 and 06_12_3
    (41-48 mm shape mismatch as labelled, 0.2-1.3 mm after swapping). No
    mid-trial swaps exist (largest single-frame change in any inter-marker
    distance: 2.7 mm). Returns a list of (trial, cluster, mapping, before_mm, after_mm).
    """
    from itertools import permutations
    fixes = []
    if len(trials) < 2:
        return fixes
    for cl, names in SWAP_CLUSTERS.items():
        shapes = {t: _shape(M, names) for t, M in trials.items()}
        ref = min(shapes, key=lambda t: np.median([np.abs(shapes[t] - s).max() for s in shapes.values()]))
        for t, M in trials.items():
            if t == ref:
                continue
            before = np.abs(shapes[t] - shapes[ref]).max()
            best, best_perm = before, None
            for perm in permutations(names):
                if perm == tuple(names):
                    continue
                d = np.abs(_shape({n: M[p] for n, p in zip(names, perm)}, names) - shapes[ref]).max()
                if d < best:
                    best, best_perm = d, perm
            if best_perm is not None and before - best >= SWAP_MIN_GAIN_MM and best <= SWAP_MAX_RESID_MM:
                moved = {n: M[p].copy() for n, p in zip(names, best_perm)}
                M.update(moved)
                fixes.append((t, cl, {n: p for n, p in zip(names, best_perm) if n != p},
                              round(float(before), 1), round(float(best), 1)))
    return fixes


def load_trial(path):
    """Raw markers with ELB_M rebuilt. Returns (markers dict, rebuilt mask, info)."""
    M = read_raw(path)
    M["ELB_M"], rebuilt, info = rebuild_marker(M)
    info.pop("pred")
    return M, rebuilt, info
