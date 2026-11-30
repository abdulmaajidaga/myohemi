"""Power grasp of the glass: contacts, friction, glass equilibrium (decision.md 14)."""
import unittest

import numpy as np

import myohemi.controller.posture as PM
from myohemi.controller.effort import effort_weights
from myohemi.controller.grasp import GRASP_LOCKED, HAND_JOINTS, load_grasp
from myohemi.models.seated import WRIST_JOINTS, seated_model


def posture(m, load, mu=1.0):
    P = PM.Posture(m, w=0.3, weights=effort_weights(m, "pcsa", 3.0), grasp=load_grasp(), glass_load=load,
                   friction=mu, free_wrist=True, fixed={j: 0.0 for j in WRIST_JOINTS})
    x = np.array([P.lo[i] if P.lo[i] == P.hi[i] else 0.0 for i in range(len(P.names))])
    x[P.names.index("elbow_flexion")] = np.radians(90)
    return P, x


class TestGrasp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = seated_model()
        cls.G = load_grasp()

    def test_stored_grasp(self):
        self.assertEqual(set(self.G["angles"]), set(HAND_JOINTS))
        bodies = {c["body"] for c in self.G["contacts"]}
        self.assertTrue({"distal_thumb", "secondmc"} <= bodies)          # thumb and palm touch the glass
        for c in self.G["contacts"]:
            self.assertAlmostEqual(np.linalg.norm(c["normal"]), 1.0, places=9)

    def test_held_and_locked_joints(self):
        P, x = posture(self.m, 0.0)
        for j in HAND_JOINTS:
            self.assertEqual(j in P.names, j not in GRASP_LOCKED)
        P.set(x)
        for j in GRASP_LOCKED:                                           # locked at the grasp angle, not 0
            jid = P.m.joint(j).id
            self.assertAlmostEqual(P.d.qpos[P.m.jnt_qposadr[jid]], self.G["angles"][j])

    def test_glass_held_by_friction(self):
        """Loaded glass: equilibrium met, contact forces inside the friction cone, carrying the weight."""
        P, x = posture(self.m, 0.25)
        A, c = P.statics(x)
        a, cost, res, lam = P.activations(x, (A, c))
        self.assertLess(res, 1e-3)
        beta = P.beta
        self.assertTrue(np.all(beta >= 0))
        gens, _ = P.contact_generators()
        F = np.concatenate([b[:, None] * g for b, g in zip(beta.reshape(-1, 4), gens)]).reshape(-1, 4, 3).sum(1)
        np.testing.assert_allclose(F.sum(axis=0), 0.25 * self.m.opt.gravity, atol=1e-3)   # hand carries the weight
        normals = beta.reshape(-1, 4).sum(1)
        self.assertGreaterEqual(normals.sum(), 0.25 * 9.81 / 1.0 - 1e-3)   # at least weight / mu

    def test_more_grip_with_load_and_less_friction(self):
        out = {}
        for load, mu in ((0.0, 1.0), (0.25, 1.0), (0.25, 0.5)):
            P, x = posture(self.m, load, mu)
            P.activations(x)
            out[(load, mu)] = P.beta.sum()
        self.assertLess(out[(0.0, 1.0)], out[(0.25, 1.0)])
        self.assertLess(out[(0.25, 1.0)], out[(0.25, 0.5)])

    def test_insensitive_to_contact_regularisation(self):
        res = {}
        old = PM.EPS_CONTACT
        try:
            for eps in (1e-4, 1e-5):
                PM.EPS_CONTACT = eps
                P, x = posture(self.m, 0.25)
                a, cost, r, lam = P.activations(x)
                res[eps] = (a, P.beta.reshape(-1, 4).sum())
        finally:
            PM.EPS_CONTACT = old
        np.testing.assert_allclose(res[1e-4][0], res[1e-5][0], atol=5e-3)   # largest: 0.003 (decision.md 14)
        self.assertAlmostEqual(res[1e-4][1], res[1e-5][1], delta=0.05 * res[1e-5][1])


if __name__ == "__main__":
    unittest.main()
