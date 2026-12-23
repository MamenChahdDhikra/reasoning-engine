"""Tests for default logic."""

import unittest

from reasoning_engine import demos
from reasoning_engine.defaults import engine as DE


class TestDefaultLogic(unittest.TestCase):
    def test_demo_theory(self):
        th = demos.demo_default_theory()
        exts = DE.find_all_extensions(th)
        self.assertGreaterEqual(len(exts), 1)
        # solar & farm are facts; dry_soil should be derivable in all exts
        for kb, _ in exts:
            self.assertIn("dry_soil", kb.positive)

    def test_robot_fleet(self):
        th = demos.robot_fleet_theory()
        exts = DE.find_all_extensions(th)
        # known result: 8 extensions (matches original TP output)
        self.assertEqual(len(exts), 8)
        # every extension has the robots and delivery facts
        for kb, _ in exts:
            self.assertIn("r1", kb.positive)
            self.assertIn("battery_low", kb.positive)
        # 'package' appears in some but not all extensions (non-monotonic)
        pkg = [("package" in kb.positive) for kb, _ in exts]
        self.assertTrue(any(pkg))
        self.assertFalse(all(pkg))

    def test_non_monotonicity(self):
        """Adding 'maintenance' to W should reduce applicable defaults."""
        th = demos.robot_fleet_theory()
        w_prime = tuple(f for f in th.W if f != ("not", ("atom", "maintenance"))) \
            + (("atom", "maintenance"),)
        th2 = DE.DefaultTheory(name="with_maint", W=w_prime, D=th.D)
        e1 = DE.find_all_extensions(th)
        e2 = DE.find_all_extensions(th2)
        self.assertNotEqual(len(e1), len(e2))


if __name__ == "__main__":
    unittest.main()
