"""Ideal gravity support: 50% of the gravity moment about shoulder elevation (bench.assist.GravitySupport)."""
from myohemi.bench.assist import GravitySupport

NAME = "gravity50"
DESCRIPTION = ("GravitySupport(0.5) on shoulder_elv: half the gravity moment of arm, hand and glass (and of the "
               "girdle moved by the shoulder rhythm) about shoulder elevation, at every posture.")


def make_assist():
    return GravitySupport(0.5, ("shoulder_elv",))
