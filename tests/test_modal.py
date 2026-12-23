"""Tests for modal logic."""

import unittest

from reasoning_engine import demos, formulas as F
from reasoning_engine.modal.parser import ModalParser


class TestModal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = demos.iot_modal_model()

    def test_frame_properties(self):
        props = self.m.frame_properties()
        self.assertTrue(props["serial"])
        self.assertFalse(props["reflexive"])
        self.assertFalse(props["symmetric"])
        self.assertFalse(props["transitive"])
        self.assertFalse(props["euclidean"])

    def test_evaluate_atoms(self):
        f = F.atom("f")
        self.assertTrue(self.m.evaluate(f, "w1"))
        self.assertFalse(self.m.evaluate(f, "w2"))

    def test_box_dia(self):
        f, m = F.atom("f"), F.atom("m")
        # w1 can reach w2 (m true) -> <>m true
        self.assertTrue(self.m.evaluate(F.DIA(m), "w1"))
        # <>f & <>m true at w1, but <>(f&m) false (exercice 5 du TD)
        self.assertTrue(self.m.evaluate(F.AND(F.DIA(f), F.DIA(m)), "w1"))
        self.assertFalse(self.m.evaluate(F.DIA(F.AND(f, m)), "w1"))

    def test_validity(self):
        p = F.atom("a")
        self.assertTrue(self.m.is_valid(F.OR(p, F.neg(p))))  # tiers exclu

    def test_parser(self):
        f = ModalParser().parse("[]f -> <>m")
        self.assertEqual(f[0], "imp")
        self.assertEqual(f[1], ("box", ("atom", "f")))
        self.assertEqual(f[2], ("dia", ("atom", "m")))


if __name__ == "__main__":
    unittest.main()
