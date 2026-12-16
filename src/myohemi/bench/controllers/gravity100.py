"""Ideal gravity support: 100% of the gravity moment about shoulder elevation (bench.assist.GravitySupport)."""
from myohemi.bench.assist import GravitySupport

NAME = "gravity100"
DESCRIPTION = ("GravitySupport(1.0) on shoulder_elv: the whole gravity moment of arm, hand and glass (and of the "
               "girdle moved by the shoulder rhythm) about shoulder elevation, at every posture.")


def make_assist():
    return GravitySupport(1.0, ("shoulder_elv",))
