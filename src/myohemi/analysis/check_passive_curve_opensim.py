"""
Diagnostic helper (no model change), run with an OpenSim Python, NOT the project env: MoBL-ARMS 4.1's own
musculotendon lengths, passive forces and moment arms at MyoArm postures, for check_passive_curve.

MyoArm was converted from MoBL-ARMS and keeps its coordinate names, so every MuJoCo joint value of a
posture (girdle rhythm coordinates included) is set on the OpenSim model as is (constraints not
re-enforced). Activation 0, muscles equilibrated (Millard2012EquilibriumMuscle, compliant tendon,
OpenSim's own curves), then per muscle: path length, fibre length / Lopt, tendon force (= passive force
along the tendon) and moment arm about shoulder_rot, shoulder_elv, elv_angle and elbow_flexion.

    conda create -p <env> -c opensim-org -c conda-forge opensim python=3.11      # OpenSim 4.6 used
    <env>/bin/python -I check_passive_curve_opensim.py MOBL_ARMS_41.osim postures_mujoco.csv out.csv

MOBL_ARMS_41.osim: the SimTK upexdyn 4.1 release (Saul et al. 2015, doi:10.1080/10255842.2014.916698);
the copy used was taken from github.com/ENGNajafpourBio/Parkinson-Tremor-Simulation-OpenSim (credits line
Saul/Murray/Goehler/Daly/Vidt/Crouch; provenance CHECK against simtk.org/projects/upexdyn).
postures_mujoco.csv: written by `python -m myohemi.analysis.check_passive_curve export`.
"""
import sys

import opensim as osim
import pandas as pd

MOMENT_COORDS = ("shoulder_rot", "shoulder_elv", "elv_angle", "elbow_flexion")


def main(osim_path, postures_csv, out_csv):
    model = osim.Model(osim_path)
    state = model.initSystem()
    coords = {model.getCoordinateSet().get(i).getName(): model.getCoordinateSet().get(i)
              for i in range(model.getCoordinateSet().getSize())}
    muscles = [model.getMuscles().get(i) for i in range(model.getMuscles().getSize())]
    P = pd.read_csv(postures_csv)
    qcols = [c for c in P.columns if c.startswith("q_") and c[2:] in coords]
    rows = []
    for _, p in P.iterrows():
        for c in qcols:
            coords[c[2:]].setValue(state, float(p[c]), False)
        for mus in muscles:
            mus.setActivation(state, 0.0)
        model.realizePosition(state)
        model.equilibrateMuscles(state)
        model.realizeDynamics(state)
        for mus in muscles:
            m = osim.Millard2012EquilibriumMuscle.safeDownCast(mus)
            row = dict(idx=int(p["idx"]), set=p["set"], muscle=mus.getName(), length=mus.getLength(state),
                       fiber_norm=mus.getNormalizedFiberLength(state), tendon_force=mus.getTendonForce(state),
                       passive_fiber_force=mus.getPassiveFiberForce(state), F0=mus.getMaxIsometricForce(),
                       ignore_tendon=bool(m.get_ignore_tendon_compliance()) if m else None)
            for c in MOMENT_COORDS:
                row[f"r_{c}"] = mus.computeMomentArm(state, coords[c])
            rows.append(row)
    pd.DataFrame(rows).to_csv(out_csv, index=False, float_format="%.6g")
    print(len(rows), "rows ->", out_csv)


if __name__ == "__main__":
    main(*sys.argv[1:4])
