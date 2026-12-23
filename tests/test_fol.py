"""Tests for the FOL module."""

import unittest

from reasoning_engine import demos
from reasoning_engine.fol.fol import FOLParser, FOLKnowledgeBase, PRED, FORALL, IMP, AND, OR


class TestFOLParser(unittest.TestCase):
    def test_parse_simple(self):
        f = FOLParser().parse("aFievre(alice)")
        self.assertEqual(f, ("pred", "aFievre", ("alice",)))

    def test_parse_forall(self):
        f = FOLParser().parse("forall X: (p(X) && q(X) => r(X))")
        self.assertEqual(f[0], "forall")
        self.assertEqual(f[1], "X")

    def test_parse_exists(self):
        f = FOLParser().parse("exists Y: parent(alice, Y)")
        self.assertEqual(f[0], "exists")


class TestFOLReasoner(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kb = demos.medical_fol_kb()
        cls.kb.reason()
        cls.parser = FOLParser()

    def q(self, s):
        return self.kb.query(self.parser.parse(s))

    def test_medical_queries(self):
        # alice: fever + cough -> flu -> sick
        self.assertTrue(self.q("aGrippe(alice)"))
        self.assertTrue(self.q("estMalade(alice)"))
        # bob: only cough -> no flu
        self.assertIsNone(self.q("aGrippe(bob)"))
        # sara: flu directly -> sick
        self.assertTrue(self.q("estMalade(sara)"))

    def test_universal_query(self):
        # every flu patient is sick (closed world over known constants)
        ans = self.kb.query(
            FORALL("X", IMP(PRED("aGrippe", "X"), PRED("estMalade", "X"))),
            closed_world=True)
        self.assertTrue(ans)

    def test_custom_kb(self):
        kb = FOLKnowledgeBase()
        kb.add(FORALL("X", IMP(PRED("parent", "X", "Y"), PRED("ancestor", "X", "Y"))))
        kb.add_fact("parent", "alice", "bob")
        kb.reason()
        self.assertIn(("ancestor", ("alice", "bob")), kb.positive)


if __name__ == "__main__":
    unittest.main()
