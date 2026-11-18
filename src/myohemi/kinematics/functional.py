"""
Stage 3a — functional joint centres and axes from rigid marker clusters.

  SCoRE (Ehrig et al. 2006, J Biomech 39:2798): the centre of rotation is the
  one point fixed in BOTH segments' local frames. Linear least squares:
      R1_i c1 + t1_i = R2_i c2 + t2_i   for every frame i.
  SARA  (Ehrig et al. 2007, J Biomech 40:2150): for a hinge, the solutions of
  the same system form a line; its direction is the right singular vector with
  the smallest singular value, and the axis passes through the least-squares
  (minimum-norm) solution.

Segments are tracked by Kabsch fits of each frame's cluster onto the cluster's
mean shape, so local coordinates are in that mean-shape frame (mm).
"""
import numpy as np

from myohemi.data.preprocess import kabsch

CLUSTERS = {
    "thorax":   ["CS_1", "CS_2", "CS_3", "CS_4"],
    "acromion": ["SA_1", "SA_2", "SA_3"],      # acromion marker cluster: tracks the scapula
    "humerus":  ["H_1", "H_2", "H_3", "H_4", "H_5", "H_6"],
    "forearm":  ["RU_1", "RU_2", "RU_3", "RU_4"],
}


def segment_poses(M, markers, frames=None):
    """(R (n,3,3), t (n,3), ref (k,3), fit_rms_mm (n,)) for a rigid cluster."""
    X = np.stack([M[m] for m in markers], axis=1)
    if frames is not None:
        X = X[frames]
    ref = X.mean(axis=0)
    Rs, ts, rms = [], [], []
    for x in X:
        R, t = kabsch(ref, x)
        Rs.append(R)
        ts.append(t)
        rms.append(np.sqrt(np.mean(np.sum((ref @ R.T + t - x) ** 2, axis=1))))
    return np.array(Rs), np.array(ts), ref, np.array(rms)


def _system(R1, t1, R2, t2):
    n = len(R1)
    A = np.concatenate([R1, -R2], axis=2).reshape(3 * n, 6)
    b = (t2 - t1).reshape(3 * n)
    return A, b


def score(R1, t1, R2, t2):
    """Centre of rotation: (c1 local to seg 1, c2 local to seg 2, residual per frame mm, singular values)."""
    A, b = _system(R1, t1, R2, t2)
    x, *_ = np.linalg.lstsq(A, b, rcond=None)
    c1, c2 = x[:3], x[3:]
    res = np.linalg.norm(np.einsum("nij,j->ni", R1, c1) + t1
                         - np.einsum("nij,j->ni", R2, c2) - t2, axis=1)
    return c1, c2, res, np.linalg.svd(A, compute_uv=False)


def sara(R1, t1, R2, t2):
    """Hinge axis: (point1, dir1 local to seg 1, point2, dir2 local to seg 2, singular values)."""
    A, b = _system(R1, t1, R2, t2)
    _, S, Vt = np.linalg.svd(A, full_matrices=False)
    v = Vt[-1]
    x, *_ = np.linalg.lstsq(A, b, rcond=None)
    d1, d2 = v[:3] / np.linalg.norm(v[:3]), v[3:] / np.linalg.norm(v[3:])
    return x[:3], d1, x[3:], d2, S


def relative_rotation_range_deg(R1, R2):
    """Spread of segment 2's orientation relative to segment 1 (largest angle from the mean)."""
    rel = np.einsum("nji,njk->nik", R1, R2)          # R1^T R2
    U, _, Vt = np.linalg.svd(rel.mean(axis=0))
    mean = U @ Vt
    ang = [np.degrees(np.arccos(np.clip((np.trace(mean.T @ r) - 1) / 2, -1, 1))) for r in rel]
    return float(np.max(ang))
