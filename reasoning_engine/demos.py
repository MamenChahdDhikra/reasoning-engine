"""Built-in demo knowledge bases reproducing the original TP examples."""

from __future__ import annotations

from . import formulas as F
from .prop.solver import KnowledgeBase
from .fol.fol import FOLKnowledgeBase, PRED, FORALL, IMP, AND as FAND
from .modal.logic import KripkeModel
from .defaults import engine as DE
from .semnet.medical import build_medical_network
from .dl.restaurant import build_restaurant_kb


# ----------------------------------------------------------------------
#  Propositional — Céphalopodes (from cephalopodes.cnf / TP1_SATReasoner)
# ----------------------------------------------------------------------

def cephalopod_kb() -> KnowledgeBase:
    """KB in CNF (DIMACS) with variables:
    1=mollusque 2=cephalopode 3=tentacules 4=encre 5=vertebre."""
    text = """c Cephalopods knowledge base
p cnf 5 5
-2 1 0
-2 3 0
-2 4 0
-2 -5 0
2 0
"""
    kb, _ = KnowledgeBase.from_dimacs(text)
    return kb


# ----------------------------------------------------------------------
#  FOL — Medical KB (from TP1_MedicalFOL.java)
# ----------------------------------------------------------------------

def medical_fol_kb() -> FOLKnowledgeBase:
    kb = FOLKnowledgeBase()
    kb.add(FORALL("X", IMP(
        FAND(PRED("aFievre", "X"), PRED("aToux", "X")),
        PRED("aGrippe", "X"))))
    kb.add(FORALL("X", IMP(
        PRED("aGrippe", "X"), PRED("estMalade", "X"))))
    kb.add_fact("aFievre", "alice")
    kb.add_fact("aToux", "alice")
    kb.add_fact("aToux", "bob")
    kb.add_fact("aGrippe", "sara")
    return kb


# ----------------------------------------------------------------------
#  Modal — IoT warehouse, 6 worlds (from model_modal_graph.py)
# ----------------------------------------------------------------------

def iot_modal_model() -> KripkeModel:
    W = {"w1", "w2", "w3", "w4", "w5", "w6"}
    R = {
        "w1": {"w1", "w2", "w3", "w4"},
        "w2": {"w2", "w3", "w5"},
        "w3": {"w1", "w4", "w6"},
        "w4": {"w4", "w5", "w6"},
        "w5": {"w2", "w5", "w6"},
        "w6": {"w3", "w4", "w6"},
    }
    V = {
        "f": {"w1", "w3", "w5"},
        "m": {"w2", "w4", "w6"},
        "a": {"w1", "w2", "w4", "w5"},
        "e": {"w3", "w5", "w6"},
    }
    return KripkeModel(W, R, V, name="IoT-warehouse")


# ----------------------------------------------------------------------
#  Default logic — robot fleet (from tp4_default_logic.py)
# ----------------------------------------------------------------------

def robot_fleet_theory() -> DE.DefaultTheory:
    R1, R2, R3, R4, R5, R6 = "r1", "r2", "r3", "r4", "r5", "r6"
    DELIV, PATROL, INSPECT = "delivery", "patrol", "inspect"
    ZONE_A, SLOW, PKG, CAM = "zoneA", "slow", "package", "camera"
    BAT_LOW, CHARGE, MAINT = "battery_low", "charging", "maintenance"
    ALERT, BLOCKED, PRIORITY = "alert", "blocked", "priority_route"

    return DE.DefaultTheory(
        name="Parc_robots_industriels",
        description=("Six robots autonomes (r1..r6) operent dans une usine. "
                     "W contient des faits certains ; D encode des regles "
                     "par defaut (comportement habituel + exceptions)."),
        W=(
            DE.atom(R1), DE.atom(R2), DE.atom(R3),
            DE.atom(R4), DE.atom(R5), DE.atom(R6),
            DE.atom(DELIV), DE.atom(ZONE_A),
            DE.imp(DE.atom(R1), DE.atom(DELIV)),
            DE.imp(DE.atom(R2), DE.atom(PATROL)),
            DE.imp(DE.atom(R3), DE.atom(INSPECT)),
            DE.imp(DE.atom(R4), DE.atom(DELIV)),
            DE.imp(DE.atom(R5), DE.atom(PATROL)),
            DE.imp(DE.atom(R6), DE.atom(INSPECT)),
            DE.atom(BAT_LOW),
            DE.imp(DE.atom(R3), DE.atom(BAT_LOW)),
            DE.imp(DE.atom(R6), DE.atom(BAT_LOW)),
            DE.neg(DE.atom(MAINT)),
        ),
        D=(
            DE.Default("d1", DE.imp(DE.atom(R1), DE.atom(DELIV)),
                       (DE.neg(DE.atom(MAINT)),), DE.atom(PKG)),
            DE.Default("d2", DE.imp(DE.atom(R4), DE.atom(DELIV)),
                       (DE.neg(DE.atom(MAINT)),), DE.atom(PKG)),
            DE.Default("d3", DE.imp(DE.atom(R2), DE.atom(PATROL)),
                       (DE.neg(DE.atom(BLOCKED)),), DE.atom(CAM)),
            DE.Default("d5", DE.imp(DE.atom(R5), DE.atom(PATROL)),
                       (DE.neg(DE.atom(BLOCKED)),), DE.atom(CAM)),
            DE.Default("d4", DE.atom(ZONE_A),
                       (DE.neg(DE.atom(MAINT)),), DE.atom(SLOW)),
            DE.Default("d6", None,
                       (DE.atom(BAT_LOW),), DE.atom(CHARGE)),
            DE.Default("d7", DE.atom(BAT_LOW),
                       (DE.neg(DE.atom(CHARGE)),), DE.atom(ALERT)),
            DE.Default("d8", DE.imp(DE.atom(R3), DE.atom(INSPECT)),
                       (DE.neg(DE.atom(PKG)),), DE.atom(CAM)),
            DE.Default("d9", DE.imp(DE.atom(R6), DE.atom(INSPECT)),
                       (DE.neg(DE.atom(PKG)),), DE.atom(CAM)),
            DE.Default("d10", DE.atom(PRIORITY),
                       (DE.neg(DE.atom(SLOW)),), DE.atom(ALERT)),
            DE.Default("d11", None,
                       (DE.neg(DE.atom(ALERT)),), DE.atom(PRIORITY)),
            DE.Default("d12", DE.atom(SLOW),
                       (DE.neg(DE.atom(PRIORITY)),), DE.atom(BLOCKED)),
        ),
    )


def demo_default_theory() -> DE.DefaultTheory:
    return DE.DefaultTheory(
        name="Demo_independante",
        description="Petite theorie agricole pour test rapide.",
        W=(DE.atom("solar"), DE.atom("farm")),
        D=(
            DE.Default("x1", DE.atom("solar"),
                       (DE.neg(DE.atom("rain")),), DE.atom("dry_soil")),
            DE.Default("x2", DE.atom("dry_soil"),
                       (DE.neg(DE.atom("flood")),), DE.atom("irrigate")),
            DE.Default("x3", None,
                       (DE.neg(DE.atom("manual_off")),), DE.neg(DE.atom("irrigate"))),
        ),
    )


# ----------------------------------------------------------------------
#  Semantic network — medical (from reseau_semantique_medical.py)
# ----------------------------------------------------------------------

def medical_semnet():
    return build_medical_network()


# ----------------------------------------------------------------------
#  Description logic — restaurant (from Logiques_Description.py)
# ----------------------------------------------------------------------

def restaurant_dl():
    return build_restaurant_kb()
