"""
Trunk forward lean from the chest-plate (CS_1–CS_4) marker cluster.

Step 1 of the two-step method: the trunk angle is *prescribed* from the SVD
normal of the plate, not solved by IK. Moved here from scripts/inject_cs_trunk.py
so the IK does not depend on a script (and on output/ existing) to import it.

Sign convention: arctan2(n·up_perp, n·fwd) gives 0 when the plate is vertical
(upright subject) and positive when the trunk leans forward, matching the
model's trunk_forward_lean DOF.
"""
import numpy as np
import pandas as pd

CS_MARKERS  = ["CS_1", "CS_2", "CS_3", "CS_4"]
UP_AXIS     = np.array([0.0, 1.0, 0.0])


def load_csv(path):
    """Load a raw MHH mocap CSV into a (marker, axis) MultiIndex DataFrame."""
    raw = pd.read_csv(path, header=[0, 1])
    current, tuples = None, []
    for col in raw.columns:
        m, ax = col
        if not str(m).startswith("Unnamed"):
            current = m.strip()
        tuples.append((current, ax))
    raw.columns = pd.MultiIndex.from_tuples(tuples)
    return raw.iloc[1:].apply(pd.to_numeric, errors="coerce").reset_index(drop=True)


def wrist_fwd_axis(df, peak_frame=None):
    """Horizontal reach direction: wrist displacement from frame 0 to peak excursion."""
    avail = [m for m in ["WRA", "WRB"] if m in df.columns.get_level_values(0)]
    if not avail:
        return np.array([1.0, 0.0, 0.0])
    wx = df[avail].xs("X", level=1, axis=1).mean(axis=1).values
    wz = df[avail].xs("Z", level=1, axis=1).mean(axis=1).values
    if peak_frame is None:
        exc = np.sqrt((wx - wx[0])**2 + (wz - wz[0])**2)
        peak_frame = int(np.nanargmax(exc))
    pf = min(peak_frame, len(wx) - 1)
    dx, dz = wx[pf] - wx[0], wz[pf] - wz[0]
    fwd = np.array([dx, 0.0, dz])
    norm = np.linalg.norm(fwd)
    return fwd / norm if norm > 1e-6 else np.array([1.0, 0.0, 0.0])


def cs_lean_rad(df, fwd_axis):
    """
    Per-frame trunk forward lean in radians from CS plate geometry.

    arctan2(n·up_perp, n·fwd):
      0   = upright  (plate normal pointing horizontally forward)
      +   = trunk leaning forward  (normal tilts upward)
      −   = trunk leaning backward (normal tilts downward)

    Ensures normal points in the general forward direction (dot(n, fwd) > 0)
    so the backward-lean case returns negative angles correctly.
    Returns None if fewer than 3 CS markers are present.
    """
    avail = [m for m in CS_MARKERS if m in df.columns.get_level_values(0)]
    if len(avail) < 3:
        return None
    x = df[avail].xs("X", level=1, axis=1).values
    y = df[avail].xs("Y", level=1, axis=1).values
    z = df[avail].xs("Z", level=1, axis=1).values
    pts = np.stack([x, y, z], axis=2)

    fwd = fwd_axis / np.linalg.norm(fwd_axis)
    up  = UP_AXIS - np.dot(UP_AXIS, fwd) * fwd
    up /= np.linalg.norm(up)

    angles = np.full(len(df), np.nan)
    for i, row in enumerate(pts):
        if np.any(np.isnan(row)):
            continue
        c = row.mean(0)
        _, _, Vt = np.linalg.svd(row - c, full_matrices=False)
        n = Vt[-1]
        n /= np.linalg.norm(n)
        if np.dot(n, fwd) < 0:   # ensure normal faces forward, not backward
            n = -n
        pf = np.dot(n, fwd)
        pu = np.dot(n, up)
        angles[i] = np.arctan2(pu, pf)   # radians: 0=upright, +=forward lean
    return angles
