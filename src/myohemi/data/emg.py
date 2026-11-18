"""
MHH surface EMG: reading and quality audit.

    python -m myohemi.data.emg --task 12            # -> output/emg_audit/

Files: data/emg/{healthy,stroke}/<subject>_<task>_<trial>.csv. Healthy subject IDs
are not zero-padded (EMG 1_12_2 = kinematics 01_12_2). Each file starts with a
line of NUL padding, then 12 comma-separated columns of raw signal (volts, no
header) at 2 kHz, in the order of the dataset's read_emgfiles.m (MUSCLES).

The EMG and kinematics are separate takes of the task, not synchronised (see
notes/decision.md), so nothing here aligns the two.
"""
import argparse
import glob
import os
from io import BytesIO

import numpy as np
import pandas as pd
from scipy.signal import butter, filtfilt, welch

from myohemi.utils.config import get_project_root, get_path

FS = 2000.0
MUSCLES = ["deltoid_clav", "biceps", "triceps", "flex_dig_sup", "ext_digitorum",
           "brachioradialis", "flex_carpi_uln", "ext_carpi_uln", "pronator_teres",
           "flex_carpi_rad", "abd_poll_brevis", "abd_digiti_min"]
EMG_DIR = os.path.join(get_project_root(), "data", "emg")


def kinematics_name(emg_trial):
    """EMG trial name -> kinematics trial name (healthy IDs zero-padded to 2)."""
    s, *rest = emg_trial.split("_")
    return "_".join([s if s.startswith("S") else s.zfill(2)] + rest)


def read_emg(path):
    """(n, 12) raw EMG in volts. NUL padding is stripped; the reader's column order applies."""
    with open(path, "rb") as f:
        raw = f.read().replace(b"\x00", b"")
    X = np.loadtxt(BytesIO(raw), delimiter=",", ndmin=2)
    if X.shape[1] != len(MUSCLES):
        raise ValueError(f"{path}: {X.shape[1]} columns, expected {len(MUSCLES)}")
    return X


def bandpass(X, lo=20.0, hi=450.0):
    b, a = butter(4, [lo / (FS / 2), hi / (FS / 2)], "band")
    return filtfilt(b, a, X, axis=0)


def envelope(X, cutoff=6.0):
    """Linear envelope: band-pass 20-450 Hz, rectify, 6 Hz low-pass."""
    b, a = butter(4, cutoff / (FS / 2))
    return filtfilt(b, a, np.abs(bandpass(X)), axis=0)


def channel_quality(X):
    """Per-channel quality metrics for one trial. Returns a list of dicts (one per muscle)."""
    n = len(X)
    Xb = bandpass(X)
    env = envelope(X)
    win = int(0.5 * FS)
    # quietest and most active 0.5 s windows of the band-passed RMS
    rms = np.sqrt(pd.DataFrame(Xb ** 2).rolling(win, center=True).mean().values)
    out = []
    f, P = welch(X - X.mean(axis=0), fs=FS, nperseg=min(2048, n), axis=0)
    band = (f >= 20) & (f <= 450)
    low = f < 20
    mains = (f >= 48) & (f <= 52)
    near = ((f >= 40) & (f < 48)) | ((f > 52) & (f <= 60))
    ends = np.r_[np.arange(int(0.1 * n)), np.arange(int(0.9 * n), n)]
    mid = np.arange(int(0.3 * n), int(0.7 * n))
    for c, mname in enumerate(MUSCLES):
        x = X[:, c]
        r = rms[:, c][~np.isnan(rms[:, c])]
        lo_rms, hi_rms = (np.min(r), np.max(r)) if len(r) else (np.nan, np.nan)
        peak = np.max(np.abs(x))
        at_peak = np.mean(np.isclose(np.abs(x), peak, rtol=0, atol=peak * 1e-6)) if peak > 0 else 1.0
        tot = P[band, c].sum()
        pband = P[:, c][band]
        cum = np.cumsum(pband)
        out.append(dict(
            muscle=mname,
            std_uV=float(np.std(x) * 1e6),
            flat=bool(np.std(x) < 1e-9),
            clip_fraction=float(at_peak),
            noise_floor_uV=float(lo_rms * 1e6),
            peak_rms_uV=float(hi_rms * 1e6),
            snr_db=float(20 * np.log10(hi_rms / lo_rms)) if lo_rms > 0 else np.nan,
            mains_ratio=float(P[mains, c].mean() / max(P[near, c].mean(), 1e-30)),
            low_freq_fraction=float(P[low, c].sum() / max(P[low | band, c].sum(), 1e-30)),
            median_freq_hz=float(f[band][np.searchsorted(cum, cum[-1] / 2)]) if tot > 0 else np.nan,
            mid_vs_ends=float(env[mid, c].mean() / max(env[ends, c].mean(), 1e-30)),
        ))
    return out, np.corrcoef(Xb.T)


def audit(task=12, out_dir=None):
    out_dir = out_dir or os.path.join(get_path("output_dir"), "emg_audit")
    os.makedirs(out_dir, exist_ok=True)
    rows, xtalk = [], []
    for g in ("healthy", "stroke"):
        for p in sorted(glob.glob(os.path.join(EMG_DIR, g, f"*_{task}_*.csv"))):
            t = os.path.splitext(os.path.basename(p))[0]
            X = read_emg(p)
            q, C = channel_quality(X)
            for r in q:
                rows.append(dict(group=g, emg_trial=t, kin_trial=kinematics_name(t),
                                 duration_s=round(len(X) / FS, 3), **r))
            iu = np.triu_indices(len(MUSCLES), 1)
            for i, j, v in zip(*iu, C[iu]):
                xtalk.append(dict(group=g, emg_trial=t, a=MUSCLES[i], b=MUSCLES[j], r=v))
    Q, XT = pd.DataFrame(rows), pd.DataFrame(xtalk)
    Q.round(4).to_csv(os.path.join(out_dir, f"quality_task{task}.csv"), index=False)
    XT.round(4).to_csv(os.path.join(out_dir, f"crosstalk_task{task}.csv"), index=False)
    return Q, XT


def main(argv=None):
    ap = argparse.ArgumentParser(description="EMG quality audit")
    ap.add_argument("--task", type=int, default=12)
    a = ap.parse_args(argv)
    Q, XT = audit(a.task)
    print(f"{Q.emg_trial.nunique()} trials x {len(MUSCLES)} channels")


if __name__ == "__main__":
    main()
