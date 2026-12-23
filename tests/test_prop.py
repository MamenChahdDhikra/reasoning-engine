"""Tests for the propositional module (CNF + DPLL + entailment)."""

import unittest

from reasoning_engine import demos, formulas as F
from reasoning_engine.prop.cnf import CNF, cnf_of_formula
from reasoning_engine.prop.solver import KnowledgeBase, is_sat, solve


class TestCNF(unittest.TestCase):
    def test_parse_dimacs(self):
        cnf = CNF.parse_dimacs("c comment\np cnf 2 2\n1 2 0\n-1 0\n")
        self.assertEqual(cnf.nvars, 2)
        self.assertEqual(len(cnf.clauses), 2)

    def test_roundtrip(self):
        cnf = CNF([[1, -2], [3]], nvars=3)
        cnf2 = CNF.parse_dimacs(cnf.to_dimacs())
        self.assertEqual(cnf.clauses, cnf2.clauses)

    def test_cnf_of_simple_formula(self):
        clauses, mapping = cnf_of_formula(F.IMP(F.atom("p"), F.atom("q")))
        # p -> q  ==  ~p | q  (plus tseitin aux clauses)
        self.assertIn(mapping["p"], [abs(l) for c in clauses for l in c])
        res = solve(CNF(clauses, max(mapping.values()) + 10))
        self.assertTrue(res.sat)


class TestDPLL(unittest.TestCase):
    def test_sat_simple(self):
        cnf = CNF([[1, 2], [-1, 2], [1, -2], [-1, -2]], nvars=2)
        # x1 XOR x2 has models? clauses: (x1|x2)&(~x1|x2)&(x1|~x2)&(~x1|~x2) -> UNSAT
        self.assertFalse(is_sat(cnf))

    def test_tautology_sat(self):
        kb = KnowledgeBase([F.OR(F.atom("p"), F.neg(F.atom("p")))])
        self.assertTrue(kb.is_consistent())


class TestEntailment(unittest.TestCase):
    def test_cephalopods(self):
        """From TP1_SATReasoner.java: BC |= mollusque, tentacules, encre,
        ~vertebre ; NOT |= vertebre."""
        kb = demos.cephalopod_kb()
        self.assertTrue(kb.entails_literal("v1"))    # mollusque
        self.assertTrue(kb.entails_literal("v2"))    # cephalopode
        self.assertTrue(kb.entails_literal("v3"))    # tentacules
        self.assertTrue(kb.entails_literal("v4"))    # encre
        self.assertFalse(kb.entails_literal("v5"))   # vertebre
        self.assertTrue(kb.entails_literal("v5", positive=False))

    def test_formula_kb(self):
        kb = KnowledgeBase([
            F.IMP(F.AND(F.atom("rain"), F.atom("cold")), F.atom("slippery")),
            F.atom("rain"), F.atom("cold"),
        ])
        self.assertTrue(kb.entails(F.atom("slippery")))
        self.assertFalse(kb.entails(F.atom("snow")))

    def test_models(self):
        kb = KnowledgeBase([F.atom("p"), F.IMP(F.atom("p"), F.atom("q"))])
        models = kb.models(limit=5)
        self.assertTrue(models)
        self.assertTrue(all(m.get("p") for m in models))
        self.assertTrue(all(m.get("q") for m in models))


if __name__ == "__main__":
    unittest.main()
