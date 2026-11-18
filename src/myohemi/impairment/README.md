# Impairment modelling

Currently empty — this is the core research contribution still to be built.

Today the project's hemiparesis is **kinematic**: generated joint angles that
look impaired. A benchmark needs it modelled at the muscle and neural level:

- reduced max isometric force (weakness)
- velocity-dependent stretch reflex (spasticity)
- abnormal flexor-synergy coupling
- elevated antagonist co-contraction

The contribution is *calibrating* these parameters so simulated motion
reproduces the FMA-stratified patient kinematics in `data/`.

Precedent to follow: `myosuite.physics.fatigue` (the 3CC-r model) shows how
MyoSuite parameterises a progressive physiological deficit.
