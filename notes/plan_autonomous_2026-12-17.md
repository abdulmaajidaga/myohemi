# Autonomous work plan (2026-12-17)

You are away. I run this until the session's usage runs out. Order: **finish A → build B → write the paper**.
Work is committed after every check that passes, so stopping at any point leaves a consistent repo.
Every decision goes into `notes/decision.md`. Every result, failures included, goes into `notes/status.md`.

## Ground rules (apply to me and to every sub-agent)

1. **No tuning against validation data.** MHH patient kinematics and EMG, Ellis 2017 and Prange 2009 are
   used for judging only. Parameters come from the literature or from the healthy subjects (as now).
2. **No fake fixes.** No clips, thresholds or caps added to make a number look right. If something fails,
   it is reported as a failure, with its cause if found.
3. **Every sub-agent works in its own git worktree** (`isolation: worktree`), on its own branch, writes
   decision.md rows for its choices, and runs the full test suite before it reports. I review every diff
   (read the code, rerun the key number) before merging. Nothing unreviewed is merged.
4. **Core model stays as it is** unless a check shows it is wrong. Extensions are switchable and off by default.
5. **Before each sub-agent starts I list how it can fail** (below) and give it the fallback in its prompt,
   so it does not stall waiting for me.
6. **Rate-limit handling:** if an agent stops on a usage limit, its partial work is kept in its worktree,
   marked unreviewed, and the agent is resumed (SendMessage) after the reset, never restarted from scratch.
7. **Long runs** (full_model ~50 min, IK ~4 min, bench runs ~50 min) go in the background. At most 3 heavy
   solver jobs at once, because each uses one core (`OMP_NUM_THREADS=1`) and they slow each other.
8. No pushes, no PRs, no external publishing, no new installs into the frozen `MyoSuite` env.
   New pip packages go only into `myohemi`, and only if needed (e.g. `gymnasium` is already a myosuite dependency).

---

## Phase A: finish design A (bench) — about 3–5 h

### A1. Diagnostic agent (passive triceps, Pick elbow) — resume, then review
- **Action:** resume the rate-limited agent with SendMessage. Ask it to finish and report what it changed.
- **Review:** read `analysis/check_passive_triceps.py`, `analysis/check_pick_elbow.py`, `output/diagnostics/*`,
  and rerun one number from each.
- **Questions it answers:**
  - (A) Is MyoArm's passive triceps moment (5.4–5.9 Nm at the elbow at the Pick/Drink postures) within human
    passive elbow-moment data? How much do bench results move if it is halved or removed (sensitivity only)?
  - (B) Why is the healthy Pick elbow 30° vs 58° measured: shoulder-centre geometry (unscaled torso),
    the cost, or the target? Why is the stroke SD 37°?
- **How it can fail and fallback:**
  - The agent cannot be resumed (context gone): start a fresh agent with the same brief, telling it which files
    already exist and that they are unreviewed.
  - No human reference values found for passive elbow moment: report "unverified", keep the model as is, and
    add it to the model card as a limitation. Do not change the muscle.
  - Its cause for (B) is only a hypothesis: record it as a hypothesis with its test, not as a fix.
- **Done when:** findings are in decision.md §15 or a new §16, model card updated, committed.

### A2. Received drive ≤ 1 as a real constraint (open item)
- **Why:** the solver lets synergy + co-contraction push the received drive above 1, which is not physical.
  The bench currently only warns (`max_drive`). This is a correctness issue, not cosmetics.
- **Approach:** add `Mc u ≤ 1` as linear constraints in the inner activation problem (the dual gains
  multipliers; or solve the inner primal with these rows). Switch `drive_cap=True/False`; I decide the default
  after seeing the results: if the constraint changes no result where max_drive ≤ 1 (must hold exactly) and
  only removes the unphysical cases, it becomes the default and the change is recorded with before/after numbers.
- **Checks:** linear default bit-identical where the cap is inactive; gradient check against finite
  differences; full test suite; rerun `full_model` (50 min, background) and compare with `full_model.csv`.
- **How it can fail and fallback:**
  - The dual becomes non-smooth and SLSQP stalls: solve the inner problem as a QP with a proper solver
    (scipy `minimize` trust-constr, or `osqp`/`cvxpy` if already installed); measure time per solve.
  - With the cap, the Ellis 2017 or sip postures become infeasible: that is a finding (the synergy at
    Dewald severity is stronger than the arm can hold), reported, and the cap stays switchable, off by default.
  - Too slow (> 3× current solve time): keep it as an option only, documented.
- **Done when:** decision row, tests, a before/after table, committed.

### A3. Bench robustness and usability (sub-agent, worktree)
- Fresh-clone install check: `pip install -e .`, then run the bench guide's commands exactly as written. Fix
  every step that fails in the docs or the code.
- Input validation: a controller that returns unknown joint names, NaN, or non-dict gets a clear error, not a
  traceback deep in the solver. Tests for each.
- A `--quick` mode (one stroke subject, Drink only, ~2 min) for first-time users, labelled as not a result.
- Multiple optima: report the branch each assisted solve lands on relative to the baseline (already
  partly there) and say so in the summary text.
- **Fallback:** if the fresh install fails for environment reasons outside the repo (mujoco/GL), document the
  requirement instead of working around it.

### A4. Documentation sync
- Update `notes/status.md` (still dated 2026-12-01: no bench, no validation, no saturating result).
- Update `docs/MODEL_CARD.md` with A1/A2 results, README "Current state" and "Roadmap".
- **Done when:** all three agree with decision.md, committed. **This closes phase A.**

### A-optional, only if A1–A4 finish early (otherwise deferred to "after the paper")
- The 6° lean shared by every model (diagnosis only: which term of the cost produces it).
- The elbow extension/flexion strength ratio (0.29 vs 0.63): sensitivity run with Ellis's ratio, as a
  documented alternative, never refitted to MHH.

---

## Phase B: design B, a muscle-level dynamic environment — about 6–10 h

**What B is:** a Gymnasium environment in `src/myohemi/envs/` where a user's controller runs in closed loop
in MuJoCo time. Two kinds of user:
- **B-exo (main):** the user supplies an exoskeleton torque policy tau(obs, t). The patient's muscles are
  driven by a fixed **reference patient controller** with the impairments applied (weakness, synergy,
  co-contraction, optional spasticity reflex). This is the dynamic counterpart of design A.
- **B-muscle (secondary):** the user drives the muscles directly (e.g. an RL agent or a neural controller);
  the impairment stages are applied between their command and the muscles. This is the "env" the
  `envs/README.md` already describes.

Existing pieces it reuses: `models.myoarm` (MyoArm + trunk), `impairment/*` (`ExcitationStage`s: weakness
`ActivationCeiling`, `LinearCoupling`/`FlexorSynergy`, co-contraction, `SpasticReflex`), the posture solver
(for reference postures and the feedforward activations), the drinking task targets.

### B1. Design note first (me, ~30 min)
- Write `notes/design_B.md`: observation, action, timestep, task (reach to glass → lift to lips → hold sip),
  episode end, score, what is held fixed, and **what B can and cannot claim**. Decide:
  - Task phases: Pick posture → Drink posture, from the healthy subjects' timing (Pick→Drink duration
    from `data/phase_indices`), no patient data used for tuning.
  - Reference patient controller: feedforward activations from the static solver at the current target
    posture (interpolated along a minimum-jerk path) + low-gain muscle-space feedback (muscle-length/velocity
    feedback, like a stretch reflex, from the literature), with the impairment stages applied to the sum.
    Gains chosen so the **healthy** arm tracks the healthy subjects; then held fixed for stroke.
  - Score: task success (hand within tolerance of the lips with the glass upright), effort (Σa² over time),
    trunk excursion, peak interaction torque, smoothness, and the same "change vs no device" logic as A.
- Record the design in decision.md §16.

### B2. Environment core (sub-agent 1, worktree)
- `envs/drink_env.py`: `MyoHemiDrinkEnv(gymnasium.Env)` with `deficits` ∈ {healthy, stroke, custom},
  `subject` (scaling from the IK), `exo_policy` or direct muscle action, `seed`.
- `envs/patient_controller.py`: the reference controller above.
- Tests: env creation, reset determinism with seed, a step with zero action, no NaN in 10 s of simulation,
  healthy controller holds the static Pick posture within 2° for 2 s (the static solution is an equilibrium,
  so this tests consistency between A and B).
- **How it can fail and fallback:**
  - The static posture is not held dynamically (drifts): first check it is a true equilibrium (residual of
    `statics` at that posture); then add the feedback term; if it still drifts, report the size of the drift
    and its cause (activation dynamics, contact, unmodelled passive forces). Do not hide it with a joint PD
    controller unless documented as "B uses a joint-space stabiliser, not muscles", and labelled.
  - MyoArm muscle dynamics too stiff for a stable step: use MuJoCo's default timestep (MyoSuite uses 0.002 s
    with frame skip 5), measure energy drift; no artificial damping beyond MyoArm's own.
  - Simulation too slow (> 20× real time): profile; fall back to fewer muscles only if they are the pinned
    wrist/finger muscles (fingers are pinned anyway), documented.

### B3. Consistency checks between A and B (sub-agent 2, worktree, after B2's first tests pass)
- For each controller in `bench/controllers/`, wrap its tau(q) as a B exo policy and run the drinking episode
  for all 7 patients and 18 healthy subjects (first trials).
- Compare B's final (hold-phase) posture and effort change with A's scorecard. Expected: same direction for
  every metric; magnitudes may differ, and every difference is explained or reported as unexplained.
- **Fallback:** if they disagree in direction, that is a finding about the quasi-static assumption and goes
  into the model card; B is still shipped, with the disagreement listed.

### B4. Dynamic validation against what the data can show (sub-agent 3, worktree)
- The MHH data has timing: compare B's healthy Pick→Drink movement (duration, peak wrist speed, elbow
  and shoulder trajectories, time-normalised) with the healthy subjects; then stroke model vs patients
  (slower, less elbow extension, more trunk?). **Judging only**; no gains refitted on patients.
- EMG timing (not amplitude, the EMG is not synchronised): deltoid/biceps onset order within the movement
  vs the MHH EMG patterns (time-normalised, per-subject).
- **Fallback:** if the reference controller cannot produce a human-like movement at all, B is shipped as an
  environment without a validated patient controller, with the controller labelled "demo", and the paper
  covers A only.

### B5. B in the bench CLI and docs (me or sub-agent 1 after B2)
- `python -m myohemi.bench run-dynamic <controller.py>` with the same scorecard format plus time series
  (`timeseries.npz`), and a rendered video option (`MUJOCO_GL=osmesa`, frames to mp4 if imageio exists).
- `docs/BENCH_GUIDE.md`: section "Dynamic bench (design B)"; `docs/MODEL_CARD.md`: B's scope and limits.
- Reference runs of the three baseline controllers, committed like A's.
- **Done when:** tests pass, reference runs committed, docs updated. **This closes phase B.**

---

## Phase C: the paper — about 4–8 h

A new manuscript in `paper/v2/` (the earlier manuscript in `paper/` is left untouched). Draft only, not submitted.

### C1. Decide the paper (me)
- **Working title:** "A stroke-impaired musculoskeletal arm, validated on drinking kinematics, as an open test
  bench for upper-limb exoskeleton controllers."
- **Target:** Journal of NeuroEngineering and Rehabilitation (open access, rehab robotics and modelling
  audience; methods + resource papers accepted). Fallback: IEEE TNSRE or J Biomech format; `elsarticle.cls`
  is already in `paper/` and works for J Biomech.
- **The claim, kept honest:** literature-based deficits on a controller calibrated on healthy subjects move the
  simulated drinking posture toward the patients' in direction, but not fully in size, and with a spurious
  trunk lean; the synergy's graded response to arm support agrees with Ellis 2017; the bench shows how an
  assistance law changes posture and effort. The abstract states the failures (shoulder 13° high, −18° lean,
  EMG magnitude) as results, not as footnotes.
- Write `paper/v2/outline.md` with every figure, table and the number each one carries, each number traced to
  a file in `output/` and a decision.md row.

### C2. Figures and tables (sub-agent 4, worktree)
- One script per figure in `src/myohemi/viz/paper_*.py`, reading only committed outputs, producing PDF + PNG
  into `paper/v2/figures/`. Figures: (1) pipeline and model, (2) IK validation, (3) healthy calibration,
  (4) stroke − healthy measured vs model at Pick and Drink, (5) ablation by deficit, (6) EMG pattern,
  (7) Ellis 2017 and Prange 2009 validation, (8) bench example (three controllers), (9) design B example
  if B4 passed.
- Visual check of every figure by me (read the PNGs) before it is used.
- **Fallback:** if a needed output is missing or stale, regenerate it (background), never retype numbers.

### C3. Text (me, sections in order; a sub-agent drafts the literature review/introduction in parallel)
- Introduction (sub-agent 5 drafts from `notes/literature_review.md`, `literature_arm_support.md`,
  `literature_values.csv`; every citation must be one already verified in those notes; no new unverified
  references; anything unverifiable is marked `[CHECK]`).
- Methods (me): data, IK, model, deficits, controller, calibration, validation protocol, bench A, bench B.
- Results (me): numbers only from outputs, each traced.
- Discussion and limitations (me): what the model gets right, what it gets wrong and why, what that means for
  someone testing a controller.
- Data/code availability, author contributions left as placeholders for you.
- `references.bib` built from the notes; compile with `latexmk` if a TeX install exists, otherwise leave
  sources and say so.

### C4. Self-review (sub-agent 6, fresh context, no worktree, read-only)
- Acts as a hostile reviewer: checks every number in the text against the outputs, every claim against the
  decision log, every citation against the notes, and lists overclaims. I fix what it finds and record
  anything I disagree with and why.

---

## After the paper, if usage remains (in order)

1. A-optional items above.
2. The healthy hand 24 mm low at Drink (diagnosis).
3. Left-arm trials (30, mirrored) as a second validation set: more patients for the stroke − healthy
   comparison. Requires a mirroring step validated on healthy subjects with both arms, if any exist.
4. Design C sketch (exoskeleton dynamics + patient controller) as a design note only.

## What you will find when you return

- A commit log with one commit per finished step, each with checks run.
- `notes/status.md` updated with where everything stands and what failed.
- A short report at the top of `notes/status.md`: done / failed / not reached, and what I would do next.
- Any open question that needs you (e.g. paywalled papers, authorship) listed there, not acted on.

## Sub-agent roster and parallelism

| When | Agent | Worktree | Task | Runs alongside |
|---|---|---|---|---|
| now | diagnostic (resumed) | its own | A1 | A2 (me), A3 |
| now | bench-usability | yes | A3 | A1, A2 |
| after A | env-core | yes | B2 (+B5) | literature draft (C3 intro) |
| after B2 tests | consistency | yes | B3 | B4 |
| after B2 tests | dynamic-validation | yes | B4 | B3 |
| after B / or if B stalls > 4 h | figures | yes | C2 | C3 |
| after A | literature-intro | yes | C3 intro | B |
| end | hostile reviewer | read-only | C4 | — |

**If B stalls** (B2 cannot hold a static posture after the fallbacks, or > 4 h without passing tests), I stop B
where it is, commit it labelled experimental, document why, and move to the paper on A alone.
