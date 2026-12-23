"""Unified facade over all reasoning engines."""

from __future__ import annotations

from . import demos, formulas as F
from .formulas import formula_to_str
from .prop.solver import KnowledgeBase as PropKB
from .prop.cnf import CNF
from .fol.fol import FOLKnowledgeBase, FOLParser, PRED, formula_to_str as fol_str
from .modal.logic import KripkeModel
from .modal.parser import ModalParser
from .defaults import engine as default_engine
from .semnet.network import SemanticNetwork, NetworkQA
from .dl.reasoner import DLR


class ReasoningEngine:
    """Single entry point for all supported reasoning paradigms."""

    # -- propositional SAT ------------------------------------------------
    @staticmethod
    def sat_solve(cnf: CNF):
        from .prop.solver import solve
        return solve(cnf)

    @staticmethod
    def prop_kb(formulas=None) -> PropKB:
        return PropKB(formulas or [])

    # -- first-order logic -------------------------------------------------
    @staticmethod
    def fol_kb() -> FOLKnowledgeBase:
        return FOLKnowledgeBase()

    @staticmethod
    def fol_parse(text: str):
        return FOLParser().parse(text)

    # -- modal logic --------------------------------------------------------
    @staticmethod
    def modal_parse(text: str):
        return ModalParser().parse(text)

    @staticmethod
    def modal_model() -> KripkeModel:
        return demos.iot_modal_model()

    # -- default logic -------------------------------------------------------
    @staticmethod
    def default_extensions(theory):
        return default_engine.find_all_extensions(theory)

    # -- semantic networks ----------------------------------------------------
    @staticmethod
    def semnet() -> SemanticNetwork:
        return demos.medical_semnet()

    @staticmethod
    def semnet_qa(net: SemanticNetwork) -> NetworkQA:
        return NetworkQA(net)

    # -- description logic -----------------------------------------------------
    @staticmethod
    def dl_kb() -> DLR:
        return demos.restaurant_dl()

    # -- demos -------------------------------------------------------------------
    @staticmethod
    def run_all_demos() -> dict:
        """Run every built-in demo, return a summary dict."""
        out = {}

        # SAT
        kb = demos.cephalopod_kb()
        out["sat"] = {
            "entails_mollusque": kb.entails_literal("v1"),
            "entails_cephalopode": kb.entails_literal("v2"),
            "entails_vertebre": kb.entails_literal("v5"),
            "entails_not_vertebre": kb.entails_literal("v5", positive=False),
        }

        # FOL
        fol = demos.medical_fol_kb()
        fol.reason()
        out["fol"] = {
            "derived": sorted(f"{p}{a}" for p, a in fol.positive),
            "query_grippe_alice": fol.query(PRED("aGrippe", "alice")),
            "query_malade_alice": fol.query(PRED("estMalade", "alice")),
            "query_grippe_bob": fol.query(PRED("aGrippe", "bob")),
            "query_malade_sara": fol.query(PRED("estMalade", "sara")),
        }

        # Modal
        m = demos.iot_modal_model()
        f, mo, a, e = (F.atom(x) for x in "fmae")
        out["modal"] = {
            "describe": m.describe(),
            "frame": m.frame_properties(),
            "w1_box_f_imp_m": m.evaluate(F.BOX(F.IMP(f, mo)), "w1"),
            "dia_f_and_m_at_w1": m.evaluate(F.DIA(F.AND(f, mo)), "w1"),
            "box_a_at_w4": m.evaluate(F.BOX(a), "w4"),
        }

        # Default logic
        th = demos.robot_fleet_theory()
        exts = default_engine.find_all_extensions(th)
        out["defaults"] = {
            "theory": th.name,
            "n_extensions": len(exts),
            "extensions": default_engine.extensions_to_dict(th, exts),
        }

        # Semantic network
        net = demos.medical_semnet()
        qa = NetworkQA(net)
        out["semnet"] = {
            "describe": net.describe(),
            "treatments_for_meningite": qa.treatments_for("meningite_bacterienne"),
            "diseases_treated_by_antiviral": qa.diseases_treated_by("antiviral"),
            "transmission_cholera": qa.property_of("cholera", "transmission"),
        }

        # Description logic
        dlr = demos.restaurant_dl()
        dlr.reason()
        out["dl"] = {
            "jules_verne_types": dlr.individual_types("le-jules-verne"),
            "gastro_instances": dlr.concept_instances("RESTAURANT_GASTRONOMIQUE"),
            "etoile_instances": dlr.concept_instances("RESTAURANT_ETOILE"),
            "subsumes_etoile_gastro": dlr.subsumes("RESTAURANT_ETOILE",
                                                 "RESTAURANT_GASTRONOMIQUE"),
            "inconsistencies": dlr.inconsistencies,
        }
        return out
