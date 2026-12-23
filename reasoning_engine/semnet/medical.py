"""Medical semantic network dataset (infectious diseases domain).

Ported from the original ``reseau_semantique_medical.py`` TP file —
same knowledge base (K01..K39), rebuilt with the engine API.
"""

from .network import SemanticNetwork


def build_medical_network() -> SemanticNetwork:
    rs = SemanticNetwork("Medical Network – Infectious Diseases")

    # -- main concepts ---------------------------------------------------
    rs.add_node("maladie", node_type="concept",
                provoque="fièvre",
                necessite="hospitalisation",
                repond_a="traitement_antimicrobien")
    rs.add_node("maladie_infectieuse", node_type="concept")
    rs.add_node("maladie_virale", node_type="concept")
    rs.add_node("maladie_bacterienne", node_type="concept",
                provoque="fièvre")
    rs.add_node("maladie_parasitaire", node_type="concept")
    rs.add_node("maladie_fongique", node_type="concept")
    rs.add_node("maladie_chronique", node_type="concept",
                resolution_spontanee=False)
    rs.add_node("maladie_aigue", node_type="concept")
    rs.add_node("maladie_respiratoire", node_type="concept",
                provoque="détresse_respiratoire",
                transmission="voie_aérienne")
    rs.add_node("maladie_vectorielle", node_type="concept",
                transmission="vecteur")
    rs.add_node("maladie_enterique", node_type="concept",
                transmission="voie_fécale-orale")
    rs.add_node("maladie_sexuellement_transmissible", node_type="concept",
                transmission="contact_direct")
    rs.add_node("maladie_neurologique_infectieuse", node_type="concept",
                provoque="convulsions")

    # -- pathogens --------------------------------------------------------
    rs.add_node("agent_pathogene", node_type="concept")
    rs.add_node("virus", node_type="concept",
                structure="acellulaire", metabolisme=False)
    rs.add_node("bacterie", node_type="concept",
                structure="procaryote_unicellulaire")
    rs.add_node("parasite", node_type="concept",
                structure="eucaryote", dependance="hote")
    rs.add_node("champignon", node_type="concept", structure="eucaryote")

    # -- treatments ---------------------------------------------------------
    rs.add_node("antibiotique", node_type="concept",
                type_traitement="antimicrobien")
    rs.add_node("antiviral", node_type="concept",
                type_traitement="antimicrobien")
    rs.add_node("antiparasitaire", node_type="concept",
                type_traitement="antimicrobien")
    rs.add_node("antifongique", node_type="concept",
                type_traitement="antimicrobien")
    rs.add_node("vaccin", node_type="concept", mode="prophylactique")
    rs.add_node("traitement_antimicrobien", node_type="concept")

    # -- disease instances ---------------------------------------------------
    rs.add_node("COVID-19", node_type="instance",
                agent="SARS-CoV-2", annee_emergence=2019)
    rs.add_node("tuberculose", node_type="instance",
                agent="Mycobacterium_tuberculosis", duree="chronique")
    rs.add_node("paludisme", node_type="instance",
                agent="Plasmodium", vecteur="moustique_anophele")
    rs.add_node("meningite_bacterienne", node_type="instance",
                agent="Neisseria_meningitidis")
    rs.add_node("grippe", node_type="instance", agent="Influenzavirus")
    rs.add_node("cholera", node_type="instance", agent="Vibrio_cholerae")
    rs.add_node("candidose", node_type="instance", agent="Candida_albicans")
    rs.add_node("VIH", node_type="instance", agent="HIV", chronique=True)
    rs.add_node("botulisme", node_type="instance",
                agent="Clostridium_botulinum", mecanisme="toxine")
    rs.add_node("bacterie_BMR", node_type="instance",
                description="bactérie multi-résistante")

    # -- modal actors ---------------------------------------------------------
    rs.add_node("OMS", node_type="modal")
    rs.add_node("climato_sceptiques", node_type="modal")
    rs.add_node("chercheurs_en_virologie", node_type="modal")
    rs.add_node("gouvernements", node_type="modal")

    L = SemanticNetwork

    # -- hierarchy ------------------------------------------------------------
    rs.add_edge("maladie_infectieuse", "maladie", L.LINK_AKO)
    rs.add_edge("maladie_virale", "maladie_infectieuse", L.LINK_AKO)
    rs.add_edge("maladie_bacterienne", "maladie_infectieuse", L.LINK_AKO)
    rs.add_edge("maladie_parasitaire", "maladie_infectieuse", L.LINK_AKO)
    rs.add_edge("maladie_fongique", "maladie_infectieuse", L.LINK_AKO)
    rs.add_edge("maladie_chronique", "maladie", L.LINK_AKO)
    rs.add_edge("maladie_aigue", "maladie", L.LINK_AKO)
    rs.add_edge("maladie_respiratoire", "maladie_infectieuse", L.LINK_AKO)
    rs.add_edge("maladie_vectorielle", "maladie_infectieuse", L.LINK_AKO)
    rs.add_edge("maladie_enterique", "maladie_infectieuse", L.LINK_AKO)
    rs.add_edge("maladie_sexuellement_transmissible",
                "maladie_infectieuse", L.LINK_AKO)
    rs.add_edge("maladie_neurologique_infectieuse",
                "maladie_infectieuse", L.LINK_AKO)

    rs.add_edge("virus", "agent_pathogene", L.LINK_AKO)
    rs.add_edge("bacterie", "agent_pathogene", L.LINK_AKO)
    rs.add_edge("parasite", "agent_pathogene", L.LINK_AKO)
    rs.add_edge("champignon", "agent_pathogene", L.LINK_AKO)

    # pathogens cause diseases
    rs.add_edge("virus", "maladie_virale", L.LINK_CAUSES)
    rs.add_edge("bacterie", "maladie_bacterienne", L.LINK_CAUSES)
    rs.add_edge("parasite", "maladie_parasitaire", L.LINK_CAUSES)
    rs.add_edge("champignon", "maladie_fongique", L.LINK_CAUSES)
    rs.add_edge("agent_pathogene", "maladie_infectieuse", L.LINK_CAUSES)

    # treatments
    rs.add_edge("antibiotique", "maladie_bacterienne", L.LINK_TREATS)
    rs.add_edge("antiviral", "maladie_virale", L.LINK_TREATS)
    rs.add_edge("antiparasitaire", "maladie_parasitaire", L.LINK_TREATS)
    rs.add_edge("antifongique", "maladie_fongique", L.LINK_TREATS)
    rs.add_edge("vaccin", "maladie_virale", L.LINK_TREATS, is_default=True)
    rs.add_edge("vaccin", "maladie_bacterienne", L.LINK_TREATS, is_default=True)

    # -- instances -------------------------------------------------------------
    rs.add_edge("COVID-19", "maladie_virale", L.LINK_ISA)
    rs.add_edge("COVID-19", "maladie_respiratoire", L.LINK_ISA)
    rs.add_edge("tuberculose", "maladie_bacterienne", L.LINK_ISA)
    rs.add_edge("tuberculose", "maladie_respiratoire", L.LINK_ISA)
    rs.add_edge("tuberculose", "maladie_chronique", L.LINK_ISA)
    rs.add_edge("paludisme", "maladie_parasitaire", L.LINK_ISA)
    rs.add_edge("paludisme", "maladie_vectorielle", L.LINK_ISA)
    rs.add_edge("meningite_bacterienne", "maladie_bacterienne", L.LINK_ISA)
    rs.add_edge("meningite_bacterienne",
                "maladie_neurologique_infectieuse", L.LINK_ISA)
    rs.add_edge("grippe", "maladie_virale", L.LINK_ISA)
    rs.add_edge("grippe", "maladie_respiratoire", L.LINK_ISA)
    rs.add_edge("cholera", "maladie_bacterienne", L.LINK_ISA)
    rs.add_edge("cholera", "maladie_enterique", L.LINK_ISA)
    rs.add_edge("candidose", "maladie_fongique", L.LINK_ISA)
    rs.add_edge("VIH", "maladie_virale", L.LINK_ISA)
    rs.add_edge("VIH", "maladie_sexuellement_transmissible", L.LINK_ISA)
    rs.add_edge("VIH", "maladie_chronique", L.LINK_ISA)
    rs.add_edge("bacterie_BMR", "bacterie", L.LINK_ISA)
    rs.add_edge("botulisme", "maladie_bacterienne", L.LINK_ISA)

    # -- exceptions --------------------------------------------------------------
    rs.add_edge("antibiotique", "bacterie_BMR", L.LINK_TREATS,
                is_exception=True)
    rs.nodes["bacterie_BMR"].add_exception(L.LINK_TREATS)

    rs.nodes["botulisme"].add_property("provoque", "paralysie_flasque")
    rs.nodes["botulisme"].add_exception("provoque_fièvre")
    rs.nodes["botulisme"].properties["provoque"] = "paralysie_flasque"

    # -- modal links ---------------------------------------------------------------
    rs.add_edge("OMS", "COVID-19", L.LINK_KNOWS)
    rs.add_edge("chercheurs_en_virologie", "antiviral", L.LINK_BELIEVES)
    rs.add_edge("gouvernements", "vaccin", L.LINK_WANTS)

    return rs
