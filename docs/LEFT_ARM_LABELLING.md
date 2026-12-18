# Labelling the left-arm trials (Pick, Drink, Place)

The 30 left-arm trials (healthy 02, 10; stroke S2, S6–S9, S18, S20, S21) are mirrored onto
the right-arm model and already processed (`notes/decision.md` §17). The one step left before
the replication analysis is **setting the Pick, Drink and Place frames of each trial by hand**.
Per the pre-registered plan (§17), these frames are never set by an algorithm. A trial without
labels is reported as missing.

## What the existing labels mean

The 77 right-arm labels (`data/phase_indices/{healthy,stroke}_phase_indices.json`) were
clicked by hand in the old `phase_selector.py`, which is not in the repository or its history.
No written rule for them exists. The paper's methods define them as the frames at which
**the hand reaches the glass (Pick)** and **the glass is at the mouth (Drink)**. Place is the
third frame: **the glass is back on the table**. Each value is a 0-based frame index into the
raw CSV at 200 Hz (frame 0 = the first data row after the two header lines).

The existing labels have these features. They are measured over the 77 labelled trials as a
description, not as a rule to apply:

| Label | Where it sits in the signals (77 right-arm trials) |
|---|---|
| **Pick** | End of the reach, before the lift. The wrist speed is at a local minimum: the median offset from the lowest speed within ±40 frames is 0 frames, and 80% fall within −1 to +14 frames. Speed at the label is 2–138 mm/s (median 30). The wrist is still at table height: median 4% of the table-to-mouth rise, max 13%. |
| **Drink** | The glass at the mouth. The wrist height is at its top: 92–100% of the rise, median 100%. The label is a median of 2 frames after the highest frame (10th–90th percentile −8 to +41). The wrist speed is at a local minimum (median offset −1 frame). |
| **Place** | The glass is put down. The wrist is back near table height (median 5% of the rise) and slow (median 15 mm/s). It comes before the hand's return to its rest position. |

A typical trial has this order: rest, reach to the glass, **Pick**, lift to the mouth,
**Drink**, glass lowered, **Place**, hand back to rest. Some stroke trials pause at the glass
before the lift (e.g. S8_12_2, frames ~400–580). Pick is the arrival at the glass, at the
start of that pause, consistent with "the hand reaches the glass".

The glass markers (`Cylinder_1/2`) cannot help. They are absent or empty (all NaN) in every
left-arm trial.

## Interactive labeller (recommended)

```bash
python -m myohemi.viz.label_tool                      # opens at the first unlabelled trial
python -m myohemi.viz.label_tool --reference 03_12_2  # a labelled right-arm trial, read-only, to calibrate
```

The window shows wrist speed, wrist height and IK elbow flexion against frame, plus a 3D
stick figure of the markers at the cursor frame. Click a panel to move the cursor; use
←/→ for ±1 frame and shift+←/→ for ±10. Keys **1 / 2 / 3** set Pick / Drink / Place at
the cursor and **0** clears the trial. **n / b** move to the next / previous trial and
**u** jumps to the next unlabelled one. Every key press saves to
`data/phase_indices/left_phase_indices.json`, which is created from the template the first
time; the template itself is never written. The title turns red if Pick < Drink < Place is
violated; the tool never corrects it. It suggests no frame. To mark a trial as
unlabellable, leave it null and add a `"_notes"` entry by hand (step 4 below).

## Material

- `output/ik4_left/label_aid/<trial>.png`: one figure per left-arm trial. It shows wrist
  speed, wrist height (lab Z) and IK elbow flexion against frame, with a tick every 50
  frames and a grid line every 10. It marks no candidate frames.
- `output/ik4_left/label_aid/reference/*.png`: six labelled right-arm trials (03_12_2,
  08_12_2, 16_12_1, S1_12_3, S11_12_3, S16_12_1) with their existing labels drawn in the
  same layout. Look at these first to calibrate your eye.
- `data/phase_indices/left_phase_indices.TEMPLATE.json`: every left-arm trial with
  `[null, null, null]`.

To regenerate the figures (the IK must have run first):

```bash
python -m myohemi.kinematics.ik_left                     # -> output/ik4_left/ (~2 min)
python -m myohemi.viz.phase_label_aid                    # left figures + template
python -m myohemi.kinematics.ik_left --right-arm-check   # labelled right-arm IK, for the reference figures' elbow panel
python -m myohemi.viz.phase_label_aid --reference --ik-dir output/ik4_left/right_arm_check/label
```

## Steps

1. Copy the template:
   `cp data/phase_indices/left_phase_indices.TEMPLATE.json data/phase_indices/left_phase_indices.json`.
   Fill in the copy only. The template stays all-null, and a test checks this.
2. Open the reference figures and check that you read Pick, Drink and Place the way the
   existing labels do.
3. For each left-arm trial, open its figure and read the three frames as integers. Use
   the 10-frame grid, and zoom in as needed. If a frame is ambiguous, read the values from
   the raw CSV or from `output/ik4_left/<group>/<trial>.csv` (the elbow) around the
   candidate.
4. Write them as `"S7_12_1.csv": [pick, drink, place]`, with Pick < Drink < Place. If a
   trial cannot be labelled (e.g. the drink is not performed), leave it `null`, add a
   `"_notes"` entry saying why, and the trial is reported as missing.
5. S6 and S18 (perinatal strokes) are outside the cohort (`data/audit.COHORT_EXCLUDED`).
   Labelling them is optional; they are not used in the analysis.
6. Rerun `python -m myohemi.kinematics.ik_left`. Every trial with three filled frames then
   takes its rest window from its own Pick label (`rest_source = label` in
   `output/ik4_left/ik_report.csv`), exactly as for the right arms. The acceptance verdict
   becomes `final`. Until then, the IK used a provisional rest window (the first 123
   frames), which raises marker RMS by about 0.7 mm. Its verdicts are provisional.
7. Commit `data/phase_indices/left_phase_indices.json`, which is tracked like the other
   labels and cannot be regenerated. Record in `notes/decision.md` §17 who labelled the
   trials and when.

Labelling needs no other code. The replication analysis that uses these labels is fixed in
§17 and has not been run.
