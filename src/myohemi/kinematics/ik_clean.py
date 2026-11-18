"""
Clean IK solver: CSV markers -> joint angles (MOT).

Scale data to model proportions, align shoulder->elbow vector to model frame,
lock phantom (correction) joints at 0, multi-start frame 0, warm-started sequential.
V_Sternum excluded — it's a chest-fixed marker; the shoulder-relative coordinate
frame used for arm markers maps it to the wrong position and breaks convergence.

Weighted Jacobian IK: per-DOF diagonal damping encodes CNS distal-to-proximal
cost hierarchy (Cirstea & Levin 2000).  Arm DOFs are cheap (0.05), SC girdle
is penalised 4x (0.20).  Trunk forward lean is prescribed from the CS plate
normal before each solve and pinned during it; lateral lean is pinned at 0.

Python:
    from myohemi.kinematics.ik_clean import run_ik
    stats = run_ik(model_xml, trc_path, mot_path, csv_path=raw_csv)

CLI:
    python -m myohemi.kinematics.ik_clean MODEL.xml <group>/trc/TRIAL.trc OUT.mot \
        [max_iters] [ignored] [sc_damping] [nosvd]

argv[5] used to set the trunk damping weight. The trunk column is masked out of
the Jacobian, so that weight never affected the result; the slot is kept only so
the positions of the later arguments do not shift. Without csv_path (always the
case on the CLI) the raw CSV is found from the <group>/trc/<trial>.trc layout.
"""
import os
import sys
import collections
import numpy as np
import mujoco
from scipy.spatial.transform import Rotation

from myohemi.utils.trc_parser import TRCParser
from myohemi.utils.config import get, get_project_root
from myohemi.kinematics import trc_data_scaler

IKResult = collections.namedtuple('IKResult', ['qpos', 'err_norm', 'steps', 'success'])

DAMPING    = 0.05   # base — arm DOFs (Tier 1)
SC_DAMPING = 0.20   # shoulder girdle (Tier 2) — default; run_ik(sc_damping=...) overrides
# Trunk DOFs are masked out of the Jacobian, so their damping entry only has to be
# non-zero to keep the normal-equation matrix non-singular. Its value is irrelevant.
TRUNK_DAMPING = 1.0

N_STARTS = 20

# Lost-tracking recovery (run_ik(recover=True)). The warm-started solve can get
# stuck against a joint limit — typically shoulder_elv at 0°, where the plane of
# elevation is singular — and stay there for the rest of the trial. A frame whose
# error exceeds both thresholds is re-solved from fresh starts; the best wins.
RECOVER_ABS_M  = 0.030   # residual norm above which a frame is a candidate (30 mm)
RECOVER_REL    = 1.5     # ... and above this multiple of the recent median error
RECOVER_WINDOW = 25      # frames in that running median
RECOVER_STARTS = 10      # random restarts, plus the frame-0 pose
IK_SKIP_MARKERS = {'V_Sternum'}

# CS markers are evaluated in the shoulder-relative frame to drive trunk_forward_lean.
CS_GLOBAL_MARKERS = {'CS_1', 'CS_2', 'CS_3', 'CS_4'}

# Grouped joint lists used to build per-DOF damping inside solve_ik.
TRUNK_JOINTS   = ['trunk_forward_lean']     # prescribed from CS plate + pinned in arm solve
LATERAL_JOINTS = ['trunk_lateral_lean']     # pinned at 0 (no signal drives it)
SC_JOINTS      = ['sternoclavicular_r2', 'sternoclavicular_r3']

# Mathematical correction joints — pinned at 0, excluded from Jacobian.
PHANTOM_JOINTS = [
    'unrotscap_r2', 'unrotscap_r3',
    'acromioclavicular_r1', 'acromioclavicular_r2', 'acromioclavicular_r3',
    'unrothum_r1', 'unrothum_r2', 'unrothum_r3',
    'shoulder1_r2',
]

# Unobservable joints — pinned at 0 for the same reason as the phantoms. The MHH
# marker set has nothing on the hand (WRA/WRB are on the distal forearm), so wrist
# flexion/deviation and the fingers have no data to fit. Left free, the solver
# bent the wrist to its limits to absorb marker offsets, and the fingers kept
# whatever random value the frame-0 multistart gave them.
WRIST_HAND_JOINTS = [
    'deviation', 'flexion',
    'cmc_abduction', 'cmc_flexion', 'mp_flexion', 'ip_flexion',
    'mcp2_flexion', 'mcp2_abduction', 'pm2_flexion', 'md2_flexion',
    'mcp3_flexion', 'mcp3_abduction', 'pm3_flexion', 'md3_flexion',
    'mcp4_flexion', 'mcp4_abduction', 'pm4_flexion', 'md4_flexion',
    'mcp5_flexion', 'mcp5_abduction', 'pm5_flexion', 'md5_flexion',
]
PINNED_JOINTS = PHANTOM_JOINTS + WRIST_HAND_JOINTS


class _Sim:
    """Holds a MuJoCo model and data (replaces MyoSuite 2.x's removed SimScene)."""

    def __init__(self, xml_path):
        self.model = mujoco.MjModel.from_xml_path(xml_path)
        self.data = mujoco.MjData(self.model)
        # SimScene ran forward kinematics on construction. Without this,
        # data.site_xpos is all zeros and marker scaling silently collapses
        # to a zero scale factor.
        mujoco.mj_forward(self.model, self.data)


def _get_dof_indices(model, joint_names):
    """Return DOF address array for the given joint names (silently skips missing)."""
    idxs = []
    for name in joint_names:
        jid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, name)
        if jid != -1:
            idxs.append(model.jnt_dofadr[jid])
    return np.array(idxs, dtype=int)


def _build_phantom_arrays(model):
    """Return (dof_indices, qpos_indices) for phantom joints using _get_dof_indices."""
    dof_idxs = _get_dof_indices(model, PINNED_JOINTS)
    qpos_idxs = []
    for name in PINNED_JOINTS:
        jid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, name)
        if jid != -1:
            qpos_idxs.append(model.jnt_qposadr[jid])
    return dof_idxs, np.array(qpos_idxs, dtype=int)


def _build_limit_arrays(model):
    """Return (qpos_indices, lows, highs) for vectorized joint-limit clamping."""
    qidxs, lows, highs = [], [], []
    for j in range(model.njnt):
        if model.jnt_limited[j]:
            qidxs.append(model.jnt_qposadr[j])
            lo, hi = model.jnt_range[j]
            lows.append(lo)
            highs.append(hi)
    return np.array(qidxs, dtype=int), np.array(lows), np.array(highs)


def _build_ik_cache(model, marker_names, dof_idxs):
    """Precompute site_ids and dof_mask (constant across all frames)."""
    site_ids, ordered_names = [], []
    for name in marker_names:
        sid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_SITE, name)
        if sid != -1:
            site_ids.append(sid)
            ordered_names.append(name)
    dof_mask = np.ones(model.nv)
    dof_mask[dof_idxs] = 0.0
    return site_ids, ordered_names, dof_mask


def solve_ik(model, data, target_vec, site_ids, dof_mask, phantom_qpos_idxs,
             limit_qidxs, limit_lo, limit_hi, sc_dofs, trunk_dofs,
             max_steps=100, convergence_threshold=0.001, max_step_size=0.5,
             sc_damping=SC_DAMPING):
    """Damped least squares on the DOFs left free by dof_mask (1 = free, 0 = pinned)."""
    nv = model.nv
    n_sites = len(site_ids)

    damping_diag = np.ones(nv) * DAMPING
    if sc_dofs.size:
        damping_diag[sc_dofs]    = sc_damping
    if trunk_dofs.size:
        damping_diag[trunk_dofs] = TRUNK_DAMPING
    damping_matrix = np.diag(damping_diag)

    for step in range(max_steps):
        data.qpos[phantom_qpos_idxs] = 0.0
        mujoco.mj_forward(model, data)

        curr     = np.concatenate([data.site_xpos[sid] for sid in site_ids])
        err      = target_vec - curr
        err_norm = np.linalg.norm(err)
        if err_norm < convergence_threshold:
            return IKResult(data.qpos.copy(), err_norm, step, True)

        jac = np.zeros((3 * n_sites, nv))
        for i, sid in enumerate(site_ids):
            mujoco.mj_jacSite(model, data, jac[3*i:3*i+3], None, sid)
        jac *= dof_mask[np.newaxis, :]

        dq = np.linalg.solve(jac.T @ jac + damping_matrix, jac.T @ err)
        dq *= dof_mask
        mujoco.mj_integratePos(model, data.qpos, np.clip(dq, -max_step_size, max_step_size), 1.0)
        data.qpos[limit_qidxs] = np.clip(data.qpos[limit_qidxs], limit_lo, limit_hi)
        mujoco.mj_forward(model, data)

    return IKResult(data.qpos.copy(), err_norm, max_steps, False)


def _load_cs_tilt(trc_path, n_frames, csv_path=None):
    """
    Load per-frame CS plate forward tilt from raw CSV via SVD plate normal.
    Returns delta-from-frame-0 array clipped to joint range, or None.
    """
    trial = os.path.splitext(os.path.basename(trc_path))[0]
    if csv_path is None:
        group_dir = os.path.dirname(os.path.dirname(os.path.abspath(trc_path)))
        group     = os.path.basename(group_dir)
        root_dir  = get_project_root()
        for candidate in [
            os.path.join(root_dir, 'data', 'kinematic', group, trial + '.csv'),
            os.path.join(root_dir, 'data', group, trial + '.csv'),
        ]:
            if os.path.exists(candidate):
                csv_path = candidate
                break
    if csv_path is None or not os.path.exists(csv_path):
        print(f"  [CS plate] no CSV found for {trial}; trunk will be zero")
        return None
    try:
        import pandas as pd
        from myohemi.kinematics.cs_plate import load_csv, wrist_fwd_axis, cs_lean_rad
        df      = load_csv(csv_path)
        fwd     = wrist_fwd_axis(df)
        tilt    = cs_lean_rad(df, fwd)
        if tilt is None:
            print(f"  [CS plate] <3 CS markers in {trial}")
            return None
        baseline = float(np.nanmean(tilt[:5]))
        delta    = tilt - baseline
        delta    = pd.Series(delta).interpolate(limit_direction='both').values
        # Sanity check: if delta exceeds ±30° the plate normal is unreliable
        # (nearly horizontal plate → normal flips sign frame-to-frame).
        if np.nanmax(np.abs(delta)) > np.radians(30):
            print(f"  [CS plate] {trial}: unreliable (delta range {np.degrees(np.nanmax(np.abs(delta))):.1f}°); trunk will be zero")
            return None
        nf       = min(len(delta), n_frames)
        out      = np.zeros(n_frames)
        out[:nf] = np.clip(delta[:nf], -0.70, 0.70)
        print(f"  [CS plate] {trial}: range [{np.degrees(out.min()):.1f}, {np.degrees(out.max()):.1f}]°")
        return out
    except Exception as e:
        print(f"  [CS plate] failed ({e}); trunk will be zero")
        return None


def run_ik(model_path, trc_path, output_path, csv_path=None, max_iters=None,
           sc_damping=SC_DAMPING, use_cs_trunk=True, scaling="segment", recover=True,
           anchor_shoulder=True, alignment="upright"):
    """
    Solve one trial and write its MOT. Returns a dict of error statistics (mm)
    and whether the CS-plate trunk prescription was applied.

    csv_path: the trial's raw CSV, used for the trunk angle. If None it is
    inferred from the <group>/trc/<trial>.trc layout.
    max_iters: per-frame iteration cap (frame 0 gets 3x); None = config value.

    Defaults are the 2026-11-18 method. The original (manuscript) method is
    scaling="arm", recover=False, anchor_shoulder=False, alignment="arm".
    Over 76 trials, subject-mean error: stroke 56.8 -> 24.4 mm, healthy
    38.6 -> 19.9 mm; better on 74 trials.
    scaling: "arm" (one whole-arm factor) or "segment" (upper arm and forearm
    separately); see trc_data_scaler.apply_retargeting.
    recover: re-solve frames where tracking was lost (see RECOVER_*).
    anchor_shoulder: place each frame's shoulder-relative arm targets at the
    model shoulder as moved by that frame's prescribed trunk lean, instead of at
    the default-pose shoulder. Without it, trunk lean pulls the model shoulder
    away from targets that stay put (V_Shoulder residual vs trunk range r = 0.61).
    alignment: how the lab frame is rotated into the model frame.
      "arm"    (original): minimal rotation taking the subject's frame-0
               shoulder->elbow vector onto the model's hanging upper arm. The task
               starts with the hand on the table, so this tilts lab vertical by
               ~65° (up to 88°), reports shoulder elevation relative to the start
               pose, and parks frame 0 at the shoulder_elv = 0 singularity.
      "upright": vertical kept; rotation about vertical only, turning the
               subject's anterior (table side of the hand-to-mouth axis) onto
               the model thorax's anterior.
    """
    out_dir = os.path.dirname(output_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    sim = _Sim(model_path)
    trc = TRCParser(trc_path)
    trc = trc_data_scaler.apply_retargeting(sim, trc, mode=scaling)

    max_iters_override = max_iters
    max_iters       = max_iters_override or get("ik_solver", "max_iterations", default=100)
    max_iters_first = max_iters_override * 3 if max_iters_override else get("ik_solver", "max_iterations_first_frame", default=1000)
    warn_thresh     = get("ik_solver", "error_warn_threshold",  default=0.030)
    fail_thresh     = get("ik_solver", "error_fail_threshold",  default=0.200)
    max_step_size   = get("ik_solver", "max_step_size",         default=0.5)
    convergence_threshold = get("ik_solver", "convergence_threshold", default=0.001)

    model_ptr, data_ptr = sim.model, sim.data

    # Alignment: rotate mocap frame so shoulder->elbow vector matches model
    markers   = trc.get_marker_names()
    ref_s_traj = trc.get_marker_data('V_Shoulder')
    sid_s = mujoco.mj_name2id(model_ptr, mujoco.mjtObj.mjOBJ_SITE, 'V_Shoulder')
    sid_e = mujoco.mj_name2id(model_ptr, mujoco.mjtObj.mjOBJ_SITE, 'V_Elbow')
    robot_s = data_ptr.site_xpos[sid_s].copy()

    r_vec = data_ptr.site_xpos[sid_e] - data_ptr.site_xpos[sid_s]
    t_s   = ref_s_traj[0] / 1000.0
    t_e   = trc.get_marker_data('V_Elbow')[0] / 1000.0
    t_vec = np.array([t_e[0], -t_e[2], t_e[1]]) - np.array([t_s[0], -t_s[2], t_s[1]])
    if alignment == "arm":
        rot, _ = Rotation.align_vectors(a=[r_vec], b=[t_vec])
    elif alignment == "upright":
        # Heading only; vertical is kept. The wrist's largest horizontal excursion
        # from frame 0 is the cup reaching the MOUTH, i.e. a movement towards the
        # body, so the subject's anterior is the reverse of it (hand starts on the
        # table in front). Model anterior = the thorax body's x-axis (OpenSim
        # convention). The shoulder->chest-plate direction was tried and rejected:
        # it sits 89-124° from the movement axis in the data vs 70° in the model.
        swap = lambda a: np.stack([a[:, 0], -a[:, 2], a[:, 1]], axis=1)
        w = swap(trc.get_marker_data('V_Wrist'))
        exc = np.linalg.norm(w[:, :2] - w[0, :2], axis=1)
        data_fwd = w[0] - w[int(np.nanargmax(exc))]
        thorax = mujoco.mj_name2id(model_ptr, mujoco.mjtObj.mjOBJ_BODY, 'thorax')
        model_fwd = data_ptr.xmat[thorax].reshape(3, 3)[:, 0]
        yaw = np.arctan2(model_fwd[1], model_fwd[0]) - np.arctan2(data_fwd[1], data_fwd[0])
        rot = Rotation.from_rotvec([0.0, 0.0, yaw])
    else:
        raise ValueError(f"alignment must be 'arm' or 'upright', not {alignment!r}")

    active_markers = [m for m in markers if m not in IK_SKIP_MARKERS]

    # Precompute IK arrays — constant across frames and files
    phantom_dofs, phantom_qpos_idxs = _build_phantom_arrays(model_ptr)
    sc_dofs      = _get_dof_indices(model_ptr, SC_JOINTS)
    trunk_dofs   = _get_dof_indices(model_ptr, TRUNK_JOINTS)    # forward lean: prescribed+pinned
    lateral_dofs = _get_dof_indices(model_ptr, LATERAL_JOINTS)  # lateral lean: pinned at 0
    limit_qidxs, limit_lo, limit_hi = _build_limit_arrays(model_ptr)
    site_ids, ordered_names, dof_mask = _build_ik_cache(model_ptr, active_markers, phantom_dofs)

    # Arm-only site list: CS markers excluded from Pass 2 cost.
    # CS geometry was already used in Pass 1 to prescribe trunk_forward_lean.
    arm_markers = [m for m in active_markers if m not in CS_GLOBAL_MARKERS]
    arm_site_ids, arm_ordered_names, _ = _build_ik_cache(model_ptr, arm_markers, phantom_dofs)

    # Default model CS site positions (trunk=0, for delta-anchored targets)
    mujoco.mj_forward(model_ptr, data_ptr)
    model_cs_default = {}
    for name in ordered_names:
        if name in CS_GLOBAL_MARKERS:
            sid = mujoco.mj_name2id(model_ptr, mujoco.mjtObj.mjOBJ_SITE, name)
            if sid != -1:
                model_cs_default[name] = data_ptr.site_xpos[sid].copy()

    # Build per-frame target position arrays
    marker_trajs = {m: trc.get_marker_data(m) for m in active_markers}
    n = trc.get_num_frames()

    # Frame-0 CS-shoulder offsets: anatomical baseline removed via delta motion
    cs_initial_rel = {
        name: (marker_trajs[name][0] - ref_s_traj[0]) / 1000.0
        for name in ordered_names if name in CS_GLOBAL_MARKERS
    }

    target_vecs     = []
    arm_target_vecs = []
    for i in range(n):
        positions     = []
        arm_positions = []
        for name in ordered_names:
            raw = marker_trajs[name][i]
            if name in CS_GLOBAL_MARKERS:
                cs_rel_i = (raw - ref_s_traj[i]) / 1000.0
                delta = cs_rel_i - cs_initial_rel[name]
                delta_model = np.array([delta[0], -delta[2], delta[1]])
                anchor = model_cs_default.get(name, robot_s)
                positions.append(anchor + delta_model)
                # CS markers excluded from arm_target_vecs (used in Pass 2)
            else:
                rel = (raw - ref_s_traj[i]) / 1000.0
                vec = np.array([rel[0], -rel[2], rel[1]])
                p = robot_s + rot.apply(vec)
                positions.append(p)
                arm_positions.append(p)
        target_vecs.append(np.concatenate(positions))
        arm_target_vecs.append(np.concatenate(arm_positions))

    default_qpos = data_ptr.qpos.copy()
    RNG = np.random.default_rng(42)

    phantom_qpos_set = set(phantom_qpos_idxs.tolist())
    # Exclude trunk (forward + lateral) from random init: both start at 0 for frame 0.
    trunk_qpos_set = set(trunk_dofs.tolist()) | set(lateral_dofs.tolist())
    free_joints = [
        (model_ptr.jnt_qposadr[j],
         bool(model_ptr.jnt_limited[j]),
         float(model_ptr.jnt_range[j][0]),
         float(model_ptr.jnt_range[j][1]))
        for j in range(model_ptr.njnt)
        if model_ptr.jnt_qposadr[j] not in phantom_qpos_set
        and model_ptr.jnt_qposadr[j] not in trunk_qpos_set
    ]

    def _random_qpos():
        q = default_qpos.copy()
        q[trunk_dofs]   = 0.0   # forward lean always neutral at frame 0
        q[lateral_dofs] = 0.0   # lateral lean always neutral at frame 0
        for qidx, limited, lo, hi in free_joints:
            q[qidx] = RNG.uniform(lo, hi) if limited else RNG.uniform(-1.0, 1.0)
        return q

    # Load CS plate tilt trajectory — used as direct trunk signal in Pass 1
    cs_tilt_rad = _load_cs_tilt(trc_path, n, csv_path) if use_cs_trunk else None

    # Two-pass IK: Pass 1 prescribes trunk_forward_lean from CS plate normal;
    # Pass 2 solves arm/SC DOFs with both trunk DOFs pinned.
    # CS markers are excluded from Pass 2 cost — they were used in Pass 1.
    arm_only_mask = dof_mask.copy()
    arm_only_mask[trunk_dofs]   = 0.0   # pin forward lean
    arm_only_mask[lateral_dofs] = 0.0   # pin lateral lean (no CS signal to drive it)

    def _set_trunk(frame_i):
        """Set forward lean from CS plate; zero lateral lean (both pinned in Pass 2)."""
        val = float(cs_tilt_rad[frame_i]) if cs_tilt_rad is not None else 0.0
        data_ptr.qpos[trunk_dofs]   = val
        data_ptr.qpos[lateral_dofs] = 0.0
        mujoco.mj_forward(model_ptr, data_ptr)
        return val

    def _solve_arms(arm_tv, max_s):
        return solve_ik(model_ptr, data_ptr, arm_tv, arm_site_ids,
                        arm_only_mask, phantom_qpos_idxs,
                        limit_qidxs, limit_lo, limit_hi, sc_dofs, trunk_dofs,
                        max_steps=max_s, convergence_threshold=convergence_threshold,
                        max_step_size=max_step_size, sc_damping=sc_damping)

    def _solve_twopass(arm_tv, frame_i, max_s):
        trunk_val = _set_trunk(frame_i)         # sets fwd lean, resets lateral to 0
        res = _solve_arms(arm_tv, max_s)        # arm+SC solve only; CS excluded from cost
        data_ptr.qpos[trunk_dofs] = trunk_val   # restore prescribed fwd lean
        mujoco.mj_forward(model_ptr, data_ptr)
        return IKResult(data_ptr.qpos.copy(), res.err_norm, res.steps, res.success)

    def solve_frame0_multistart(arm_target_vec):
        trunk_val = _set_trunk(0)
        print(f"  Frame 0 trunk={np.degrees(trunk_val):.2f}°")
        best_a = None
        for s in range(N_STARTS):
            q = default_qpos.copy() if s == 0 else _random_qpos()
            q[trunk_dofs]   = trunk_val
            q[lateral_dofs] = 0.0
            data_ptr.qpos[:] = q
            mujoco.mj_forward(model_ptr, data_ptr)
            res = _solve_arms(arm_target_vec, max_iters_first)
            if best_a is None or res.err_norm < best_a.err_norm:
                best_a = res
        final_qpos = best_a.qpos.copy()
        final_qpos[trunk_dofs] = trunk_val
        data_ptr.qpos[:] = final_qpos
        mujoco.mj_forward(model_ptr, data_ptr)
        return IKResult(final_qpos, best_a.err_norm, best_a.steps, best_a.success)

    recover_rng = np.random.default_rng(1234)   # separate stream: leaves frame 0 untouched

    if anchor_shoulder:
        # Shoulder position with only the trunk moved (everything else at default),
        # per frame, as a shift from the default-pose shoulder used to build targets.
        d_anchor = mujoco.MjData(model_ptr)
        shift = np.zeros((n, 3))
        for i in range(n):
            d_anchor.qpos[:] = default_qpos
            d_anchor.qpos[trunk_dofs] = float(cs_tilt_rad[i]) if cs_tilt_rad is not None else 0.0
            mujoco.mj_kinematics(model_ptr, d_anchor)
            shift[i] = d_anchor.site_xpos[sid_s] - robot_s
        n_arm = len(arm_site_ids)
        arm_target_vecs = [tv + np.tile(shift[i], n_arm) for i, tv in enumerate(arm_target_vecs)]

    def _recover(arm_tv, frame_i, current):
        """Re-solve frame_i from the frame-0 pose and random poses; keep the best."""
        trunk_val = _set_trunk(frame_i)
        best = current
        starts = [qs[0]] + [None] * RECOVER_STARTS
        for q0 in starts:
            if q0 is None:
                q0 = default_qpos.copy()
                for qidx, limited, lo, hi in free_joints:
                    q0[qidx] = recover_rng.uniform(lo, hi) if limited else recover_rng.uniform(-1.0, 1.0)
            q = q0.copy()
            q[trunk_dofs]   = trunk_val
            q[lateral_dofs] = 0.0
            data_ptr.qpos[:] = q
            mujoco.mj_forward(model_ptr, data_ptr)
            r = _solve_arms(arm_tv, max_iters_first)
            if r.err_norm < best.err_norm:
                best = IKResult(r.qpos.copy(), r.err_norm, r.steps, r.success)
        final = best.qpos.copy()
        final[trunk_dofs] = trunk_val
        data_ptr.qpos[:] = final
        mujoco.mj_forward(model_ptr, data_ptr)
        return IKResult(final, best.err_norm, best.steps, best.success)

    qs, frame_errors, marker_errors = [], [], []
    n_recovered = 0
    for i, (tv, arm_tv) in enumerate(zip(target_vecs, arm_target_vecs)):
        if i == 0:
            res = solve_frame0_multistart(arm_tv)
            print(f"  Frame 0 best ({N_STARTS} starts): {res.err_norm*1000:.2f} mm")
        else:
            res = _solve_twopass(arm_tv, i, max_iters)
            if recover:
                recent = np.median(frame_errors[-RECOVER_WINDOW:])
                if res.err_norm > RECOVER_ABS_M and res.err_norm > RECOVER_REL * recent:
                    better = _recover(arm_tv, i, res)
                    if better.err_norm < res.err_norm:
                        n_recovered += 1
                    res = better
        qs.append(res.qpos.copy())
        frame_errors.append(res.err_norm)
        # Diagnostic only (does not affect the solve): residual per arm marker,
        # measured at the pose actually written out.
        fit = np.concatenate([data_ptr.site_xpos[sid] for sid in arm_site_ids])
        marker_errors.append(np.linalg.norm((arm_tv - fit).reshape(-1, 3), axis=1))

    errs_mm = np.array(frame_errors) * 1000
    print(f"FINAL_MEAN_ERROR: {np.mean(errs_mm):.4f}")
    print(f"  P95: {np.percentile(errs_mm, 95):.4f} mm | Max: {np.max(errs_mm):.4f} mm")
    print(f"  Frames > {warn_thresh*1000:.0f}mm: {np.sum(errs_mm > warn_thresh*1000)}/{n} | "
          f"> {fail_thresh*1000:.0f}mm: {np.sum(errs_mm > fail_thresh*1000)}/{n}")

    names = [mujoco.mj_id2name(model_ptr, mujoco.mjtObj.mjOBJ_JOINT, i)
             for i in range(model_ptr.njnt)]
    # Lateral lean is pinned at 0 throughout; zeroing it here is belt-and-braces.
    time_arr = np.arange(len(qs)) / trc.get_data_rate()
    with open(output_path, 'w') as f:
        f.write("dataset\nversion=1\nnRows={}\nnColumns={}\ninDegrees=no\nendheader\n".format(
            len(qs), len(names) + 1))
        f.write("time\t" + "\t".join(names) + "\n")
        for i, q in enumerate(qs):
            q_out = q.copy()
            q_out[lateral_dofs] = 0.0
            f.write(f"{time_arr[i]:.6f}\t" + "\t".join(f"{x:.6f}" for x in q_out) + "\n")

    marker_mm = np.mean(marker_errors, axis=0) * 1000
    # mean/p95/max_err_mm: per-frame residual norm over ALL arm markers stacked
    # (what FINAL_MEAN_ERROR prints) — not a per-marker average.
    return {
        "n_frames": n,
        **{f"{name}_mm": float(v) for name, v in zip(arm_ordered_names, marker_mm)},
        "mean_err_mm": float(np.mean(errs_mm)),
        "p95_err_mm": float(np.percentile(errs_mm, 95)),
        "max_err_mm": float(np.max(errs_mm)),
        "cs_trunk": cs_tilt_rad is not None,
        "recovered_frames": n_recovered,
    }


def main(argv=None):
    argv = sys.argv if argv is None else argv
    if len(argv) < 4:
        sys.exit(__doc__)
    max_iters = int(argv[4]) if len(argv) > 4 and argv[4] != "0" else None
    sc_damping = float(argv[6]) if len(argv) > 6 else SC_DAMPING
    use_cs_trunk = not (len(argv) > 7 and argv[7] == "nosvd")
    run_ik(argv[1], argv[2], argv[3], max_iters=max_iters,
           sc_damping=sc_damping, use_cs_trunk=use_cs_trunk)


if __name__ == '__main__':
    main()
