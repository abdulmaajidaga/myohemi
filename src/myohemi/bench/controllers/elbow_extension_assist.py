"""Constant elbow-extension assistance, 2 N m (bench.assist.ConstantTorque).

Sign (bench.assist): + = toward increasing joint angle. elbow_flexion increases with flexion
(0 = extended), so -2 N m on elbow_flexion assists extension (checked in tests/test_bench.py: it
lowers the triceps drive and raises the elbow flexors' at a flexed posture).
"""
from myohemi.bench.assist import ConstantTorque

NAME = "elbow_extension_assist"
DESCRIPTION = "ConstantTorque: -2 N m on elbow_flexion (assisting extension) at every posture."


def make_assist():
    return ConstantTorque({"elbow_flexion": -2.0})
