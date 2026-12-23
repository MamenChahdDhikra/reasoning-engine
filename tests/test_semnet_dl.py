"""Tests for semantic networks and description logic."""

import unittest

from reasoning_engine import demos
from reasoning_engine.semnet.network import NetworkQA, SemanticNetwork


class TestSemanticNetwork(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.net = demos.medical_semnet()
        cls.qa = NetworkQA(cls.net)

    def test_structure(self):
        self.assertGreater(len(self.net.nodes), 30)
        self.assertIn("COVID-19", self.net.nodes)

    def test_hierarchy(self):
        types = self.qa.types_of("COVID-19")
        self.assertIn("maladie_virale", types)
        self.assertIn("maladie_infectieuse", types)
        self.assertIn("maladie", types)

    def test_treatments(self):
        tr = self.qa.treatments_for("meningite_bacterienne")
        self.assertIn("antibiotique", tr)
        # BMR exception: antibiotique must NOT treat bacterie_BMR
        diseases = self.qa.diseases_treated_by("antibiotique")
        self.assertNotIn("bacterie_BMR", diseases)

    def test_properties(self):
        self.assertEqual(self.qa.property_of("cholera", "transmission"),
                         "voie_fécale-orale")
        # botulisme exception: provoque = paralysie_flasque, not fièvre
        self.assertEqual(self.qa.property_of("botulisme", "provoque"),
                         "paralysie_flasque")


class TestDescriptionLogic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kb = demos.restaurant_dl()
        cls.kb.reason()

    def test_instances(self):
        self.assertEqual(self.kb.concept_instances("RESTAURANT_ETOILE"),
                         ["le-jules-verne"])
        self.assertEqual(self.kb.concept_instances("CHEF_ETOILE"),
                         ["chef-ducasse", "chef-robuchon"])
        self.assertEqual(self.kb.concept_instances("PLAT_SIGNATURE"),
                         ["boeuf-bourguignon"])

    def test_inferred_membership(self):
        # Jules Verne is inferred GASPO + RESTAURANT (not just asserted ETOILE)
        types = self.kb.individual_types("le-jules-verne")
        self.assertIn("RESTAURANT_GASTRONOMIQUE", types)
        self.assertIn("RESTAURANT", types)

    def test_subsumption(self):
        self.assertTrue(self.kb.subsumes("RESTAURANT_ETOILE",
                                         "RESTAURANT_GASTRONOMIQUE"))
        self.assertTrue(self.kb.subsumes("RESTAURANT_GASTRONOMIQUE",
                                         "RESTAURANT"))
        self.assertFalse(self.kb.subsumes("RESTAURANT_RAPIDE",
                                          "RESTAURANT_GASTRONOMIQUE"))

    def test_fillers(self):
        fillers = self.kb.fillers("le-jules-verne", "propose")
        self.assertEqual(len(fillers), 5)

    def test_no_inconsistencies(self):
        self.assertEqual(self.kb.inconsistencies, [])


if __name__ == "__main__":
    unittest.main()
