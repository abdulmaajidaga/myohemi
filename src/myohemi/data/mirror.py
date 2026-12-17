"""
Mirroring of left-arm trials onto the right-arm model (decision.md §17).

    from myohemi.data.mirror import left_arm_trials, load_mirrored

The lab frame is Z-up with X running from the subject's right to left (stage-1
audit). Reflecting the scene in the subject's mid-sagittal plane is X -> -X for
every marker; a left arm then has the geometry of a right arm and goes through
the unchanged right-arm pipeline (position-based marker names, IK, stage 3).

Side-specific names. Of the 21 markers (+ the 2 glass markers) only the chest
plate's are named by side: CS_1 -> CS_4 (and CS_2 -> CS_3) runs from the
subject's right to left, and the plate is worn the same way whichever arm is
tested (CS_1 -> CS_4 lies 0.97-1.00 along +X in all 30 left-arm trials, as in
the right-arm ones). After X -> -X that edge would run left -> right, so the
plate's names are swapped (CS_1 <-> CS_4, CS_2 <-> CS_3), which restores the
convention every downstream heading uses. Every other name is anatomical
(ELB_L/ELB_M lateral/medial, WRA/WRB radial/ulnar, SA_1-3 and RU_1-4 are
re-assigned by position afterwards; H_1-6 and the cylinder markers are only ever
used as rigid clusters), so a reflection leaves them correct.

Mirroring is an involution: mirror(mirror(M)) == M exactly.
"""
import os

import numpy as np

from myohemi.data.audit import limb_labels, list_trials, read_raw

LAB_X = 0                                          # subject's right -> left
SIDE_SWAP = {"CS_1": "CS_4", "CS_4": "CS_1", "CS_2": "CS_3", "CS_3": "CS_2"}


def mirror_markers(M):
    """New marker dict reflected in the lab's Y-Z plane (X -> -X), side-specific names swapped.

    Keys that are not (n, 3) marker arrays (e.g. bookkeeping entries starting
    with '_') are copied unchanged.
    """
    out = {}
    for name, v in M.items():
        if name.startswith("_") or np.ndim(v) != 2 or np.shape(v)[1] != 3:
            out[name] = v
            continue
        w = np.array(v, dtype=float, copy=True)
        w[:, LAB_X] = -w[:, LAB_X]
        out[SIDE_SWAP.get(name, name)] = w
    return out


def load_mirrored(path):
    """Raw left-arm trial, mirrored. Same reader as the right arms (no filter, no fill)."""
    return mirror_markers(read_raw(path))


def left_arm_trials():
    """Every trial whose folder says tl = left: [(group, folder, path)], sorted by path.

    These are the 30 set-aside left-arm trials (healthy 02, 10; stroke S2,
    S6-S9, S18, S20, S21). The tested limb comes from the folder name (`dl`/`tl`
    = dominant/tested limb).
    """
    return sorted(((g, f, p) for g, f, p in list_trials() if limb_labels(f)[1] == "left"),
                  key=lambda r: r[2])


def trial_name(path):
    return os.path.splitext(os.path.basename(path))[0]
