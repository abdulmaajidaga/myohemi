"""
Batch IK: raw CSV -> TRC -> MOT for every included trial, in parallel.

    python -m myohemi.kinematics.batch                    # all 77 trials -> output/ik/
    python -m myohemi.kinematics.batch --trials S5_12_1 03_12_2 --jobs 2
    python -m myohemi.kinematics.batch --out output/ik_try --groups stroke

Writes <out>/<group>/trc/<trial>.trc, <out>/<group>/mot/<trial>.mot,
<out>/logs/<trial>.log (the solver's console output) and <out>/ik_report.csv.

"Included trials" are the top-level CSVs in data/kinematic/{healthy,stroke}/;
subfolders (outlier/, corrupted/, tl = left/, ...) are deliberately skipped.
Each trial is solved independently, so the order and the job count do not
change any result.
"""
import os

# One BLAS thread per worker: N processes x N threads oversubscribes the CPU.
# Must be set before numpy is first imported.
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import contextlib
import csv
import glob
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed

from myohemi.utils.config import get_path
from myohemi.data.convert_csv2trc import convert
from myohemi.kinematics.ik_clean import run_ik

GROUPS = ("stroke", "healthy")

# Top-level trials that cannot be processed, with the reason. Skipped, not failed.
EXCLUDED_TRIALS = {
    "15_12_1": "ELB_M (medial epicondyle) has no data in any frame",
}


def subject_of(trial):
    """'S5_12_1' -> 'S5', '03_12_2' -> '03' (subject id is the first field)."""
    return trial.split("_")[0]


def find_trials(groups=GROUPS, only=None, include_excluded=False):
    """[(group, trial, csv_path)] for top-level CSVs, optionally filtered by trial name."""
    out = []
    for g in groups:
        for p in sorted(glob.glob(os.path.join(get_path(f"data_{g}"), "*.csv"))):
            t = os.path.splitext(os.path.basename(p))[0]
            if t in EXCLUDED_TRIALS and not include_excluded:
                continue
            if only is None or t in only:
                out.append((g, t, p))
    return out


def process_trial(group, trial, csv_path, out_root, model_path, max_iters=None,
                  scaling="segment", recover=True, anchor_shoulder=True, alignment="upright"):
    """CSV -> TRC -> MOT for one trial. Never raises; failures go in the row."""
    trc = os.path.join(out_root, group, "trc", trial + ".trc")
    mot = os.path.join(out_root, group, "mot", trial + ".mot")
    log = os.path.join(out_root, "logs", trial + ".log")
    os.makedirs(os.path.dirname(log), exist_ok=True)
    row = {"group": group, "subject": subject_of(trial), "trial": trial}
    t0 = time.time()
    with open(log, "w") as fh, contextlib.redirect_stdout(fh):
        try:
            convert(csv_path, trc)
            row.update(run_ik(model_path, trc, mot, csv_path=csv_path,
                              max_iters=max_iters, scaling=scaling, recover=recover,
                              anchor_shoulder=anchor_shoulder, alignment=alignment))
            row["status"] = "ok"
        except Exception:
            traceback.print_exc(file=fh)
            row["status"] = "error"
    row["seconds"] = round(time.time() - t0, 1)
    return row


def write_report(rows, path):
    keys = ["group", "subject", "trial", "status", "cs_trunk", "recovered_frames", "n_frames",
            "mean_err_mm", "p95_err_mm", "max_err_mm"]
    extra = sorted({k for r in rows for k in r if k.endswith("_mm") and k not in keys})
    keys += extra + ["seconds"]
    rows = sorted(rows, key=lambda r: (r["group"], r["trial"]))
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: (round(v, 4) if isinstance(v, float) else v)
                        for k, v in r.items()})


def summarise(rows):
    """Per-group summary. Averages per SUBJECT first, so trial counts don't weight it."""
    lines = []
    for g in GROUPS:
        ok = [r for r in rows if r["group"] == g and r["status"] == "ok"]
        if not ok:
            continue
        by_subj = {}
        for r in ok:
            by_subj.setdefault(r["subject"], []).append(r["mean_err_mm"])
        subj_means = [sum(v) / len(v) for v in by_subj.values()]
        lines.append(
            f"{g:8s} {len(ok):3d} trials / {len(by_subj):2d} subjects | "
            f"error mm: subject-mean {sum(subj_means) / len(subj_means):6.2f}, "
            f"trial range {min(r['mean_err_mm'] for r in ok):6.2f}-"
            f"{max(r['mean_err_mm'] for r in ok):6.2f} | "
            f"no CS trunk: {sum(not r['cs_trunk'] for r in ok)}")
    bad = [r["trial"] for r in rows if r["status"] != "ok"]
    if bad:
        lines.append(f"FAILED ({len(bad)}): {' '.join(bad)} -- see logs/")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=os.path.join(get_path("output_dir"), "ik"))
    ap.add_argument("--groups", nargs="+", choices=GROUPS, default=list(GROUPS))
    ap.add_argument("--trials", nargs="+", default=None, help="trial names, e.g. S5_12_1")
    ap.add_argument("--jobs", type=int, default=os.cpu_count())
    ap.add_argument("--max-iters", type=int, default=None)
    ap.add_argument("--model", default=get_path("mujoco_arm_model"))
    # Defaults = current method. The original (manuscript) method is
    #   --scaling arm --no-recover --no-anchor-shoulder --alignment arm   (or --original)
    ap.add_argument("--scaling", choices=["arm", "segment"], default="segment")
    ap.add_argument("--recover", action=argparse.BooleanOptionalAction, default=True,
                    help="re-solve frames where tracking was lost")
    ap.add_argument("--anchor-shoulder", action=argparse.BooleanOptionalAction, default=True,
                    help="anchor arm targets at the trunk-moved shoulder")
    ap.add_argument("--alignment", choices=["arm", "upright"], default="upright")
    ap.add_argument("--original", action="store_true",
                    help="the original method: shorthand for the four flags above")
    a = ap.parse_args(argv)
    if a.original:
        a.scaling, a.recover, a.anchor_shoulder, a.alignment = "arm", False, False, "arm"

    trials = find_trials(a.groups, set(a.trials) if a.trials else None)
    for t, why in EXCLUDED_TRIALS.items():
        if a.trials is None or t in a.trials:
            print(f"skipping {t}: {why}")
    if not trials:
        sys.exit("no trials matched")
    out_root = os.path.abspath(a.out)
    print(f"{len(trials)} trials -> {out_root} ({a.jobs} jobs)")

    rows, t0 = [], time.time()
    with ProcessPoolExecutor(max_workers=a.jobs) as ex:
        futs = [ex.submit(process_trial, g, t, p, out_root, a.model, a.max_iters, a.scaling,
                          a.recover, a.anchor_shoulder, a.alignment)
                for g, t, p in trials]
        for i, f in enumerate(as_completed(futs), 1):
            r = f.result()
            rows.append(r)
            err = f"{r['mean_err_mm']:6.2f} mm" if r["status"] == "ok" else "ERROR"
            print(f"[{i:2d}/{len(trials)}] {r['trial']:10s} {err}  ({r['seconds']}s)", flush=True)

    report = os.path.join(out_root, "ik_report.csv")
    write_report(rows, report)
    print(f"\n{summarise(rows)}\nreport: {report}  ({time.time() - t0:.0f}s total)")
    return 0 if all(r["status"] == "ok" for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
