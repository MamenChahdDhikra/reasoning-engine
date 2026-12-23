"""Restaurant & World Cuisine DL knowledge base.

Ported from the original ``Logiques_Description.py`` TP file (TP5),
rebuilt on the pure-Python DLR engine (no owlready2/Java needed).
"""

from . import expr as E
from .reasoner import DLR


def build_restaurant_kb() -> DLR:
    kb = DLR(name="restauration")

    # -- TBox : definitions ---------------------------------------------
    kb.define("RESTAURANT_GASTRONOMIQUE", E.AND(
        "RESTAURANT",
        E.MIN(1, "emploie", "CHEF"),
        E.MIN(5, "propose", "PLAT"),
        E.MIN(1, "possede", "CERTIFICATION"),
    ))
    kb.define("RESTAURANT_ETOILE", E.AND(
        "RESTAURANT_GASTRONOMIQUE",
        E.SOME("possede", "ETOILE_MICHELIN"),
    ))
    kb.define("RESTAURANT_BISTRONOMIQUE", E.AND(
        "RESTAURANT",
        E.NOT(E.SOME("possede", "CERTIFICATION")),
    ))
    kb.define("RESTAURANT_VEGETARIEN", E.AND(
        "RESTAURANT",
        E.ALL("propose", E.AND("PLAT", E.NOT(E.SOME("contient", "VIANDE")))),
    ))
    kb.define("RESTAURANT_RAPIDE", E.AND(
        "RESTAURANT",
        E.MAX(3, "propose", "PLAT"),
    ))
    kb.define("CHEF_ETOILE", E.AND(
        "CHEF",
        E.SOME("prepare", "PLAT"),
        E.SOME("possede", "CHEF_CERTIFIE"),
    ))
    kb.define("PLAT_SIGNATURE", E.AND(
        "PLAT",
        E.SOME("contient", "PRODUIT_LOCAL"),
        E.MIN(1, "accompagne", "BOISSON"),
    ))

    # atomic hierarchy (PRODUIT_LOCAL ⊑ INGREDIENT etc.)
    kb.subclass("PRODUIT_LOCAL", "INGREDIENT")
    kb.subclass("VIANDE", "INGREDIENT")
    kb.subclass("ALLERGEN", "INGREDIENT")
    kb.subclass("CHEF_CERTIFIE", "CERTIFICATION")
    kb.subclass("ETOILE_MICHELIN", "CERTIFICATION")

    # disjointness + GCIs
    kb.disjoint("RESTAURANT_GASTRONOMIQUE", "RESTAURANT_RAPIDE")
    kb.implies("RESTAURANT", E.MIN(1, "propose", "PLAT"))
    kb.implies("PLAT_SIGNATURE", E.MIN(1, "accompagne", "BOISSON"))

    # -- ABox : individuals ----------------------------------------------
    for ind, c in [
        ("le-jules-verne", "RESTAURANT_ETOILE"),
        ("la-tour-argent", "RESTAURANT_GASTRONOMIQUE"),
        ("chez-omar", "RESTAURANT_BISTRONOMIQUE"),
        ("mcdonalds", "RESTAURANT_RAPIDE"),
        ("le-jardin-vert", "RESTAURANT_VEGETARIEN"),
        ("chef-ducasse", "CHEF_ETOILE"),
        ("chef-robuchon", "CHEF_ETOILE"),
        ("chef-sara", "CHEF"),
        ("boeuf-bourguignon", "PLAT_SIGNATURE"),
        ("couscous-royal", "PLAT"),
        ("burger-vegan", "PLAT"),
        ("soupe-tomate", "PLAT"),
        ("tarte-tatin", "PLAT"),
        ("salade-nicoise", "PLAT"),
        ("truffe", "PRODUIT_LOCAL"),
        ("agneau", "VIANDE"),
        ("pois-chiche", "INGREDIENT"),
        ("lactose", "ALLERGEN"),
        ("etoile-michelin", "ETOILE_MICHELIN"),
        ("label-bio", "CERTIFICATION"),
        ("cert-ducasse", "CHEF_CERTIFIE"),
        ("cert-robuchon", "CHEF_CERTIFIE"),
        ("vin-bordeaux", "BOISSON"),
        ("eau-minerale", "BOISSON"),
    ]:
        kb.instance(ind, c)

    # -- ABox : role assertions -------------------------------------------
    for src, tgt, role in [
        ("le-jules-verne", "chef-ducasse", "emploie"),
        ("le-jules-verne", "boeuf-bourguignon", "propose"),
        ("le-jules-verne", "tarte-tatin", "propose"),
        ("le-jules-verne", "soupe-tomate", "propose"),
        ("le-jules-verne", "salade-nicoise", "propose"),
        ("le-jules-verne", "couscous-royal", "propose"),
        ("le-jules-verne", "etoile-michelin", "possede"),
        ("la-tour-argent", "chef-robuchon", "emploie"),
        ("la-tour-argent", "couscous-royal", "propose"),
        ("la-tour-argent", "soupe-tomate", "propose"),
        ("la-tour-argent", "boeuf-bourguignon", "propose"),
        ("la-tour-argent", "tarte-tatin", "propose"),
        ("la-tour-argent", "salade-nicoise", "propose"),
        ("la-tour-argent", "label-bio", "possede"),
        ("chez-omar", "chef-sara", "emploie"),
        ("chez-omar", "couscous-royal", "propose"),
        ("mcdonalds", "burger-vegan", "propose"),
        ("le-jardin-vert", "burger-vegan", "propose"),
        ("le-jardin-vert", "soupe-tomate", "propose"),
        ("chef-ducasse", "boeuf-bourguignon", "prepare"),
        ("chef-ducasse", "tarte-tatin", "prepare"),
        ("chef-ducasse", "cert-ducasse", "possede"),
        ("chef-robuchon", "soupe-tomate", "prepare"),
        ("chef-robuchon", "salade-nicoise", "prepare"),
        ("chef-robuchon", "cert-robuchon", "possede"),
        ("chef-sara", "couscous-royal", "prepare"),
        ("boeuf-bourguignon", "truffe", "contient"),
        ("boeuf-bourguignon", "vin-bordeaux", "accompagne"),
        ("couscous-royal", "agneau", "contient"),
        ("couscous-royal", "pois-chiche", "contient"),
    ]:
        kb.related(src, tgt, role)

    return kb
